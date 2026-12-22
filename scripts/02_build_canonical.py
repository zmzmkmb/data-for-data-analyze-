#!/usr/bin/env python3
"""
Step 2: Build the canonical Zstd Parquet dataset, AST-based orthogonal tags,
loss-masking action_spans, workspace routing, and metadata/manifest.parquet.
"""
from __future__ import annotations

import ast
import gc
import hashlib
import json
import re
import time
import warnings
from collections import Counter, defaultdict
from pathlib import Path

warnings.filterwarnings("ignore", category=SyntaxWarning)

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "raw_hf"
META_DIR = ROOT / "metadata"
OUT_DIR = ROOT / "data" / "canonical"

ACTION_TAG_RE = re.compile(r"<(Analyze|Understand|Code|Execute|Answer)>(.*?)</\1>", re.DOTALL)
CODE_FENCE_RE = re.compile(r"```(?:python)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
DATA_FILE_RE = re.compile(
    r'"name"\s*:\s*"([^"]+)"(?:\s*,\s*"size"\s*:\s*"([^"]*)")?'
    r"|([A-Za-z0-9_\-./]+\.(?:csv|xlsx|xls|db|sqlite|json|md|txt|tex|parquet))",
    re.IGNORECASE,
)

# Exact Python symbol/module -> method category mapping
AST_METHOD_RULES: dict[str, set[str]] = {
    "classification": {
        "RandomForestClassifier", "LogisticRegression", "XGBClassifier", "LGBMClassifier",
        "CatBoostClassifier", "SVC", "LinearSVC", "NuSVC", "DecisionTreeClassifier",
        "ExtraTreesClassifier", "GradientBoostingClassifier", "AdaBoostClassifier",
        "KNeighborsClassifier", "GaussianNB", "MultinomialNB", "BernoulliNB", "MLPClassifier",
        "roc_auc_score", "accuracy_score", "f1_score", "precision_score", "recall_score",
        "confusion_matrix", "classification_report", "log_loss", "StratifiedKFold",
    },
    "regression": {
        "LinearRegression", "Ridge", "Lasso", "ElasticNet", "SGDRegressor",
        "RandomForestRegressor", "XGBRegressor", "LGBMRegressor", "CatBoostRegressor",
        "SVR", "LinearSVR", "DecisionTreeRegressor", "ExtraTreesRegressor",
        "GradientBoostingRegressor", "AdaBoostRegressor", "KNeighborsRegressor", "MLPRegressor",
        "mean_squared_error", "root_mean_squared_error", "mean_absolute_error", "r2_score",
        "OLS", "GLS", "WLS", "Logit", "Probit", "linregress",
    },
    "clustering_dimred": {
        "KMeans", "MiniBatchKMeans", "DBSCAN", "HDBSCAN", "OPTICS", "AgglomerativeClustering",
        "GaussianMixture", "MeanShift", "SpectralClustering", "Birch",
        "PCA", "IncrementalPCA", "TruncatedSVD", "TSNE", "UMAP", "MDS", "Isomap",
        "silhouette_score", "calinski_harabasz_score", "davies_bouldin_score",
    },
    "time_series": {
        "ARIMA", "SARIMAX", "AutoReg", "ExponentialSmoothing", "SimpleExpSmoothing", "Holt",
        "Prophet", "seasonal_decompose", "STL", "adfuller", "kpss", "acf", "pacf",
        "plot_acf", "plot_pacf", "auto_arima", "TimeSeriesSplit", "grangercausalitytests",
    },
    "anomaly_detection": {
        "IsolationForest", "LocalOutlierFactor", "OneClassSVM", "EllipticEnvelope",
        "zscore", "iqr", "DBSCAN",
    },
    "statistical_testing": {
        "ttest_ind", "ttest_rel", "ttest_1samp", "mannwhitneyu", "wilcoxon",
        "chi2_contingency", "chisquare", "fisher_exact", "f_oneway", "kruskal",
        "friedmanchisquare", "shapiro", "normaltest", "kstest", "anderson",
        "pearsonr", "spearmanr", "kendalltau", "anova_lm", "multipletests",
    },
    "visualization": {
        "matplotlib", "pyplot", "seaborn", "plotly", "altair", "bokeh", "savefig",
    },
    "sql_db": {
        "sqlite3", "sqlalchemy", "psycopg2", "pymysql", "read_sql", "read_sql_query",
    },
    "eda_stats": {
        "describe", "corr", "cov", "value_counts", "skew", "kurt", "quantile", "crosstab",
    },
}

# Precompile reverse lookup
SYMBOL_TO_METHODS: dict[str, list[str]] = defaultdict(list)
for _m, _syms in AST_METHOD_RULES.items():
    for _s in _syms:
        SYMBOL_TO_METHODS[_s].append(_m)

FALLBACK_SYMBOL_RE = re.compile(
    r"\b(" + "|".join(re.escape(s) for s in sorted(SYMBOL_TO_METHODS, key=len, reverse=True)) + r")\b"
)
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)

# Prompt hint patterns (applied ONLY on stripped instruction text)
EXCLUDE_FALSE_PHRASES_RE = re.compile(
    r"\b(?:standard industrial classification|scientific classification|classification round|"
    r"international classification|animal classification|taxonomic classification|ihsaa classification|"
    r"classification of\s+(?:animals|plants|species|diseases|goods|industries))\b",
    re.IGNORECASE,
)
PROMPT_CLS_RE = re.compile(
    r"\b(?:classification\s+(?:model|task|problem|algorithm|report|accuracy|pipeline)|"
    r"binary\s+classification|multi-?class\s+classification|classify\s+(?:the|each|whether|into)|"
    r"predict\s+whether|logistic\s+regression)\b",
    re.IGNORECASE,
)
PROMPT_REG_RE = re.compile(
    r"\b(?:regression\s+(?:model|task|problem|analysis|line|coefficient)|"
    r"linear\s+regression|ridge\s+regression|lasso\s+regression|predict\s+(?:the\s+)?(?:price|value|score|amount|sales|revenue|continuous))\b",
    re.IGNORECASE,
)
CONSTRAINED_REPORT_RE = re.compile(
    r"\b(?:markdown\s+report|executive\s+summary|structured\s+report|report\s+(?:format|structure|sections?|must\s+include)|"
    r"word\s+limit|at\s+least\s+\d+\s+sections?)\b",
    re.IGNORECASE,
)

EXEC_ERROR_RE = re.compile(
    r"(?:Traceback \(most recent call last\):|\b(?:SyntaxError|NameError|TypeError|ValueError|KeyError|IndexError|"
    r"FileNotFoundError|ImportError|ModuleNotFoundError|AttributeError|ZeroDivisionError|RuntimeError|"
    r"sqlite3\.OperationalError|pd\.errors\.)\b)",
)

CANONICAL_ABILITY_MAP = {
    "data_preparation": "data_prep",
    "data_validation": "data_prep",
    "data_integration": "data_prep",
    "data_analysis": "analysis",
    "numerical_calculation": "analysis",
    "reasoning": "analysis",
    "structural_understanding": "analysis",
    "data_modeling": "modeling",
    "data_visualization": "visualization",
    "data_insight": "insight_report",
    "code_generation": "code_generation",
    "instruction_following": "instruction_following",
}

FILE_SPECS = [
    # Stage 1 - DS (9)
    ("stage1_single", "reasoning_ds", "reasoning/SKGInstruct_199989.json", "distillation", "passive_inline", "passive_qa", "8k"),
    ("stage1_single", "reasoning_ds", "reasoning/TableGPT_29448.json", "distillation", "passive_inline", "passive_qa", "8k"),
    ("stage1_single", "reasoning_ds", "reasoning/TableQA_distillation_39301.json", "distillation", "passive_inline", "passive_qa", "8k"),
    ("stage1_single", "reasoning_ds", "reasoning/TableQA_refinement_39301.json", "refinement", "passive_inline", "passive_qa", "8k"),
    ("stage1_single", "reasoning_ds", "reasoning/dscode_16338.json", "distillation", "passive_inline", "single_turn_code", "8k"),
    ("stage1_single", "reasoning_ds", "reasoning/file_any_2520.json", "distillation", "active_workspace", "passive_qa", "8k"),
    ("stage1_single", "reasoning_ds", "reasoning/file_csv_3007.json", "distillation", "active_workspace", "passive_qa", "8k"),
    ("stage1_single", "reasoning_ds", "reasoning/file_database_3833.json", "distillation", "active_workspace", "passive_qa", "8k"),
    ("stage1_single", "reasoning_ds", "reasoning/file_xlsx_3663.json", "distillation", "active_workspace", "passive_qa", "8k"),
    # Stage 1 - General (5)
    ("stage1_single", "reasoning_general", "reasoning/code_20000.json", "distillation", "passive_inline", "passive_qa", "8k"),
    ("stage1_single", "reasoning_general", "reasoning/math_20000.json", "distillation", "passive_inline", "passive_qa", "8k"),
    ("stage1_single", "reasoning_general", "reasoning/science_20000.json", "distillation", "passive_inline", "passive_qa", "8k"),
    ("stage1_single", "reasoning_general", "reasoning/other_19998.json", "distillation", "passive_inline", "passive_qa", "8k"),
    ("stage1_single", "reasoning_general", "reasoning/instruction_following_20000.json", "distillation", "passive_inline", "passive_qa", "8k"),
    # Stage 2a - Interaction Task (5)
    ("stage2a_coldstart", "interaction_task", "interation/data_analysis_3936.json", "multi_agent_traj", "active_workspace", "explicit_agent_task", "32k"),
    ("stage2a_coldstart", "interaction_task", "interation/data_cleaning_1616.json", "multi_agent_traj", "active_workspace", "explicit_agent_task", "32k"),
    ("stage2a_coldstart", "interaction_task", "interation/data_insight_1062.json", "multi_agent_traj", "active_workspace", "explicit_agent_task", "32k"),
    ("stage2a_coldstart", "interaction_task", "interation/data_pipeline_3601.json", "multi_agent_traj", "active_workspace", "explicit_agent_task", "32k"),
    ("stage2a_coldstart", "interaction_task", "interation/data_preparation_3311.json", "multi_agent_traj", "active_workspace", "explicit_agent_task", "32k"),
    # Stage 2a - Interaction Research (7)
    ("stage2a_coldstart", "interaction_research", "interation/research_data_analysis_1339.json", "multi_agent_traj", "active_workspace", "open_ended_research", "32k"),
    ("stage2a_coldstart", "interaction_research", "interation/research_data_insight_1351.json", "multi_agent_traj", "active_workspace", "open_ended_research", "32k"),
    ("stage2a_coldstart", "interaction_research", "interation/research_data_preparation_488.json", "multi_agent_traj", "active_workspace", "open_ended_research", "32k"),
    ("stage2a_coldstart", "interaction_research", "interation/research_database_818.json", "multi_agent_traj", "active_workspace", "open_ended_research", "32k"),
    ("stage2a_coldstart", "interaction_research", "interation/research_other_3505.json", "multi_agent_traj", "active_workspace", "open_ended_research", "32k"),
    ("stage2a_coldstart", "interaction_research", "interation/research_report_generation_4327.json", "multi_agent_traj", "active_workspace", "open_ended_research", "32k"),
    ("stage2a_coldstart", "interaction_research", "interation/research_xlsx_848.json", "multi_agent_traj", "active_workspace", "open_ended_research", "32k"),
]

CANONICAL_SCHEMA = pa.schema([
    ("sample_id", pa.string()),
    ("content_sha256", pa.string()),
    ("curriculum_stage", pa.string()),
    ("source_group", pa.string()),
    ("raw_source_path", pa.string()),
    ("raw_id", pa.string()),
    ("seed_dataset_id", pa.string()),
    ("synthesis_variant", pa.string()),
    ("input_mode", pa.string()),
    ("messages", pa.list_(pa.struct([("role", pa.string()), ("content", pa.string())]))),
    ("trajectory_text", pa.string()),
    ("action_spans", pa.list_(pa.struct([
        ("tag", pa.string()),
        ("start_char", pa.int32()),
        ("end_char", pa.int32()),
        ("train_loss", pa.bool_()),
    ]))),
    ("has_understand_tag", pa.bool_()),
    ("tag_protocol_valid", pa.bool_()),
    ("max_seq_bucket", pa.string()),
    ("input_tokens", pa.int32()),
    ("output_tokens", pa.int32()),
    ("total_tokens", pa.int32()),
    ("workspace_id", pa.string()),
    ("workspace_root", pa.string()),
    ("workspace_rel_path", pa.string()),
    ("workspace_link_status", pa.string()),
    ("declared_files", pa.list_(pa.struct([
        ("name", pa.string()),
        ("ext", pa.string()),
        ("size_str", pa.string()),
    ]))),
    ("upstream_eval", pa.struct([
        ("ability", pa.string()),
        ("difficulty", pa.string()),
        ("quality", pa.string()),
    ])),
    ("canonical_ability", pa.list_(pa.string())),
    ("reward_type", pa.string()),
    ("reward_spec_json", pa.string()),
    ("has_valid_reward_target", pa.bool_()),
    ("env_class", pa.string()),
    ("external_knowledge", pa.string()),
])


def parse_actions(traj: str | None) -> tuple[list[dict], bool, bool, int, int, bool, bool]:
    """Parse 5 action tags, check strict coverage, and compute execution error/recovery signals."""
    if not traj:
        return [], False, False, 0, 0, False, False

    spans = []
    has_understand = False
    n_code = 0
    n_err = 0
    last_was_err = False
    recovered = False

    covered_chars = 0
    for m in ACTION_TAG_RE.finditer(traj):
        tag = m.group(1)
        body = m.group(2)
        s, e = m.start(), m.end()
        spans.append({
            "tag": tag,
            "start_char": s,
            "end_char": e,
            "train_loss": (tag != "Execute"),
        })
        covered_chars += (e - s)
        if tag == "Understand":
            has_understand = True
        elif tag == "Code":
            n_code += 1
        elif tag == "Execute":
            if EXEC_ERROR_RE.search(body):
                n_err += 1
                last_was_err = True
            else:
                if last_was_err:
                    recovered = True
                last_was_err = False

    stripped_len = len(traj.strip())
    # Valid if >=1 span, ends with Answer, and non-whitespace outside tags is negligible
    outside_non_ws = len(ACTION_TAG_RE.sub("", traj).strip())
    valid = (
        len(spans) > 0
        and spans[-1]["tag"] == "Answer"
        and outside_non_ws == 0
        and stripped_len > 0
    )
    unresolved = (n_err > 0 and last_was_err)
    return spans, has_understand, valid, n_code, n_err, recovered, unresolved


def parse_code_ast_methods(traj: str | None, spans: list[dict]) -> tuple[list[str], bool]:
    """Extract Python code blocks from <Code> spans and parse AST for method tags."""
    if not traj or not spans:
        return [], True
    methods: set[str] = set()
    all_valid = True
    for sp in spans:
        if sp["tag"] != "Code":
            continue
        block = traj[sp["start_char"]:sp["end_char"]]
        inner = block[len("<Code>"):-len("</Code>")]
        fences = CODE_FENCE_RE.findall(inner)
        code_texts = fences if fences else [inner]
        for code in code_texts:
            cleaned_lines = [
                ln for ln in code.splitlines()
                if not ln.lstrip().startswith(("%", "!"))
            ]
            cleaned = "\n".join(cleaned_lines).strip()
            if not cleaned:
                continue
            try:
                tree = ast.parse(cleaned)
            except SyntaxError:
                all_valid = False
                for fm in FALLBACK_SYMBOL_RE.finditer(cleaned):
                    for m in SYMBOL_TO_METHODS.get(fm.group(1), []):
                        methods.add(m)
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        for m in SYMBOL_TO_METHODS.get(top, []):
                            methods.add(m)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        for part in node.module.split("."):
                            for m in SYMBOL_TO_METHODS.get(part, []):
                                methods.add(m)
                    for alias in node.names:
                        for m in SYMBOL_TO_METHODS.get(alias.name, []):
                            methods.add(m)
                elif isinstance(node, ast.Name):
                    for m in SYMBOL_TO_METHODS.get(node.id, []):
                        methods.add(m)
                elif isinstance(node, ast.Attribute):
                    for m in SYMBOL_TO_METHODS.get(node.attr, []):
                        methods.add(m)
    return sorted(methods), all_valid


def extract_instruction_only(prompt_text: str) -> str:
    """Strip '# Data' file manifest and tables so filename/column terms don't cause false positives."""
    idx = prompt_text.find("# Data")
    if idx != -1:
        return prompt_text[:idx]
    return prompt_text


def extract_declared_files(prompt_text: str) -> tuple[list[dict], list[str]]:
    """Extract declared file names/extensions from '# Data' or fallback to URL-stripped prompt."""
    idx = prompt_text.find("# Data")
    if idx != -1:
        search_text = prompt_text[idx:]
    else:
        search_text = URL_RE.sub(" ", prompt_text)
    if not search_text:
        return [], []
    seen = set()
    files = []
    exts = set()
    for m in DATA_FILE_RE.finditer(search_text):
        fname = m.group(1) or m.group(3)
        size_str = m.group(2) or ""
        if not fname:
            continue
        base = Path(fname).name
        if base in seen:
            continue
        seen.add(base)
        ext = Path(base).suffix.lower().lstrip(".")
        if ext in ("db", "sqlite"):
            exts.add("sqlite_db")
        elif ext in ("xls", "xlsx"):
            exts.add("xlsx")
        elif ext in ("md", "txt", "tex"):
            exts.add("md_txt")
        elif ext:
            exts.add(ext)
        files.append({"name": base, "ext": ext, "size_str": size_str})
    return files, sorted(exts)


def infer_prompt_hints(prompt_text: str) -> list[str]:
    inst = extract_instruction_only(prompt_text)
    inst_clean = EXCLUDE_FALSE_PHRASES_RE.sub(" ", inst)
    hints = []
    if PROMPT_CLS_RE.search(inst_clean):
        hints.append("classification")
    if PROMPT_REG_RE.search(inst_clean):
        hints.append("regression")
    return hints


def turns_bucket(n_code: int) -> str:
    if n_code <= 0:
        return "turns_0_no_code"
    if n_code <= 3:
        return "turns_1_3"
    if n_code <= 7:
        return "turns_4_7"
    return "turns_8_plus"


def map_canonical_ability(ability_str: str | None) -> list[str]:
    if not ability_str:
        return []
    raw = ability_str.strip()
    items: list[str]
    if raw.startswith("["):
        try:
            parsed = ast.literal_eval(raw)
            items = [str(x) for x in parsed] if isinstance(parsed, (list, tuple)) else [raw]
        except Exception:
            items = re.split(r"[,;|]", raw)
    else:
        items = re.split(r"[,;|]", raw)

    out = set()
    for tok in items:
        norm = re.sub(r"[^a-z0-9]+", "_", tok.strip().lower()).strip("_")
        if not norm:
            continue
        out.add(CANONICAL_ABILITY_MAP.get(norm, norm))
    return sorted(out)


def build_workspace_lookup() -> tuple[set[str], dict[frozenset[str], list[str]]]:
    ws_table = pq.read_table(META_DIR / "workspace_index.parquet")
    valid_paths: set[str] = set()
    ws_files: dict[str, set[str]] = defaultdict(set)
    for row in ws_table.to_pylist():
        rel = row["workspace_rel_path"]
        if rel:
            valid_paths.add(rel)
            ws_files[rel].add(row["filename"])
    sig_to_ws: dict[frozenset[str], list[str]] = defaultdict(list)
    for rel, fset in ws_files.items():
        sig_to_ws[frozenset(fset)].append(rel)
    return valid_paths, sig_to_ws


def main() -> None:
    t0 = time.time()
    valid_ws_paths, sig_to_ws = build_workspace_lookup()
    manifest_rows: list[dict] = []

    # 1. Process JSON files (Stage 1 & Stage 2a)
    for stage, sgroup, rel_path, syn_var, input_mode, default_style, seq_bucket in FILE_SPECS:
        src_file = RAW_DIR / rel_path
        stem = Path(rel_path).stem
        is_research = stem.startswith("research_")
        with open(src_file, "r", encoding="utf-8") as f:
            records = json.load(f)

        out_rows = []
        for idx, rec in enumerate(records):
            sample_id = f"{stage}:{sgroup}:{stem}:{idx}"
            msgs = rec.get("messages") or []
            user_text = ""
            asst_text = ""
            norm_msgs = []
            for m in msgs:
                r = str(m.get("role", ""))
                c = str(m.get("content", ""))
                norm_msgs.append({"role": r, "content": c})
                if r == "user" and not user_text:
                    user_text = c
                elif r == "assistant":
                    asst_text = c

            traj = asst_text if asst_text.strip() else None
            content_sha256 = hashlib.sha256(
                (user_text.strip() + "\0" + (traj or "")).encode("utf-8")
            ).hexdigest()

            spans, has_und, tag_valid, n_code, n_err, recovered, unresolved = parse_actions(traj)
            code_methods, code_valid = parse_code_ast_methods(traj, spans)
            prompt_hints = infer_prompt_hints(user_text)
            decl_files, data_fmts = extract_declared_files(user_text)

            # Task style
            if stage == "stage2a_coldstart" and is_research:
                inst_only = extract_instruction_only(user_text)
                t_style = "constrained_report" if CONSTRAINED_REPORT_RE.search(inst_only) else "open_ended_research"
            else:
                t_style = default_style

            # Workspace link inference for active_workspace offline trajectories
            ws_rel = None
            ws_root = None
            ws_status = "none_passive"
            if input_mode == "active_workspace":
                if decl_files:
                    fnames = frozenset(d["name"] for d in decl_files)
                    matches = sig_to_ws.get(fnames, [])
                    if len(matches) == 1:
                        ws_rel = matches[0]
                        ws_root = "/".join(ws_rel.split("/")[:2])
                        ws_status = "inferred_manifest"
                    else:
                        ws_status = "unlinked_offline_only"
                else:
                    ws_status = "unlinked_offline_only"

            raw_id = str(rec.get("id")) if rec.get("id") is not None else None
            seed_id = raw_id if is_research else None

            ev = rec.get("evaluation") or {}
            ev_ability = str(ev["ability"]) if ev.get("ability") else None
            ev_diff = str(ev["difficulty"]) if ev.get("difficulty") is not None else None
            ev_qual = str(ev["quality"]) if ev.get("quality") is not None else None

            in_tok = int(rec["input_tokens"]) if rec.get("input_tokens") is not None else None
            out_tok = int(rec["output_tokens"]) if rec.get("output_tokens") is not None else None
            tot_tok = int(rec["total_tokens"]) if rec.get("total_tokens") is not None else None

            out_rows.append({
                "sample_id": sample_id,
                "content_sha256": content_sha256,
                "curriculum_stage": stage,
                "source_group": sgroup,
                "raw_source_path": rel_path,
                "raw_id": raw_id,
                "seed_dataset_id": seed_id,
                "synthesis_variant": syn_var,
                "input_mode": input_mode,
                "messages": norm_msgs,
                "trajectory_text": traj,
                "action_spans": spans,
                "has_understand_tag": has_und,
                "tag_protocol_valid": tag_valid,
                "max_seq_bucket": seq_bucket,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "total_tokens": tot_tok,
                "workspace_id": None,
                "workspace_root": ws_root,
                "workspace_rel_path": ws_rel,
                "workspace_link_status": ws_status,
                "declared_files": decl_files,
                "upstream_eval": {"ability": ev_ability, "difficulty": ev_diff, "quality": ev_qual},
                "canonical_ability": map_canonical_ability(ev_ability),
                "reward_type": "none_sft",
                "reward_spec_json": None,
                "has_valid_reward_target": False,
                "env_class": None,
                "external_knowledge": None,
            })

            manifest_rows.append({
                "sample_id": sample_id,
                "content_sha256": content_sha256,
                "curriculum_stage": stage,
                "source_group": sgroup,
                "raw_source_path": rel_path,
                "raw_id": raw_id,
                "seed_dataset_id": seed_id,
                "synthesis_variant": syn_var,
                "input_mode": input_mode,
                "task_style": t_style,
                "interaction_turns_bucket": turns_bucket(n_code),
                "code_methods": code_methods,
                "code_syntax_valid": code_valid,
                "prompt_method_hints": prompt_hints,
                "n_code_turns": n_code,
                "n_exec_errors": n_err,
                "has_debug_recovery": recovered,
                "has_unresolved_error": unresolved,
                "has_understand_tag": has_und,
                "tag_protocol_valid": tag_valid,
                "max_seq_bucket": seq_bucket,
                "total_tokens": tot_tok,
                "workspace_id": None,
                "workspace_rel_path": ws_rel,
                "workspace_link_status": ws_status,
                "data_formats": data_fmts,
                "upstream_difficulty": ev_diff,
                "upstream_quality": ev_qual,
                "canonical_ability": map_canonical_ability(ev_ability),
                "reward_type": "none_sft",
                "has_valid_reward_target": False,
                "is_prompt_dup": False,
            })

        out_path = OUT_DIR / stage / sgroup / f"{stem}.parquet"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pylist(out_rows, schema=CANONICAL_SCHEMA), out_path, compression="zstd")
        print(f"Wrote {len(out_rows):,} rows -> {out_path.relative_to(ROOT)}")
        del records, out_rows
        gc.collect()

    # 2. Process RL Parquet files (Stage 2b)
    rl_specs = [
        ("rl_datatask", "RL/datatask.parquet", "data/files", "verifiable_exact", "explicit_agent_task"),
        ("rl_research", "RL/reseach.parquet", "data/bird", "rubric_llm_judge", "open_ended_research"),
        ("rl_qa", "RL/qa.parquet", None, "verifiable_exact", "passive_qa"),
    ]
    for sgroup, rel_path, ws_root, rew_type, t_style in rl_specs:
        stem = Path(rel_path).stem
        tbl = pq.read_table(RAW_DIR / rel_path)
        rows = tbl.to_pylist()
        seen_prompts: set[tuple[str, str]] = set()
        out_rows = []

        for idx, rec in enumerate(rows):
            sample_id = f"stage2b_rl:{sgroup}:{stem}:{idx}"
            prompt_list = rec.get("prompt") or []
            norm_msgs = [{"role": str(m.get("role", "")), "content": str(m.get("content", ""))} for m in prompt_list]
            user_text = norm_msgs[0]["content"] if norm_msgs else (rec.get("input_seq") or "")
            out_seq = rec.get("output_seq")
            traj = out_seq if (out_seq and str(out_seq).strip()) else None
            if traj:
                norm_msgs.append({"role": "assistant", "content": traj})

            content_sha256 = hashlib.sha256(
                (user_text.strip() + "\0" + (traj or "")).encode("utf-8")
            ).hexdigest()

            spans, has_und, tag_valid, n_code, n_err, recovered, unresolved = parse_actions(traj)
            code_methods, code_valid = parse_code_ast_methods(traj, spans)
            prompt_hints = infer_prompt_hints(user_text)
            decl_files, data_fmts = extract_declared_files(user_text)

            ws_id = (rec.get("workspace_id") or "").strip() or None
            if ws_root and ws_id:
                ws_rel = f"{ws_root}/{ws_id}"
                ws_status = "upstream_exact" if ws_rel in valid_ws_paths else "unlinked_offline_only"
            else:
                ws_rel = None
                ws_status = "none_passive"

            prompt_key = (ws_id or "", user_text)
            is_dup = prompt_key in seen_prompts
            seen_prompts.add(prompt_key)

            rspec = rec.get("reward_spec") or {}
            gt = (rspec.get("ground_truth") or "").strip() if isinstance(rspec, dict) else ""
            if rew_type == "verifiable_exact":
                valid_reward = bool(gt)
            else:
                valid_reward = True

            out_rows.append({
                "sample_id": sample_id,
                "content_sha256": content_sha256,
                "curriculum_stage": "stage2b_rl",
                "source_group": sgroup,
                "raw_source_path": rel_path,
                "raw_id": None,
                "seed_dataset_id": None,
                "synthesis_variant": "rl_prompt",
                "input_mode": "active_workspace" if ws_rel else "passive_inline",
                "messages": norm_msgs,
                "trajectory_text": traj,
                "action_spans": spans,
                "has_understand_tag": has_und,
                "tag_protocol_valid": tag_valid,
                "max_seq_bucket": "32k",
                "input_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
                "workspace_id": ws_id,
                "workspace_root": ws_root,
                "workspace_rel_path": ws_rel,
                "workspace_link_status": ws_status,
                "declared_files": decl_files,
                "upstream_eval": {"ability": None, "difficulty": None, "quality": None},
                "canonical_ability": [],
                "reward_type": rew_type,
                "reward_spec_json": json.dumps(rspec, ensure_ascii=False),
                "has_valid_reward_target": valid_reward,
                "env_class": rec.get("env_class"),
                "external_knowledge": rec.get("external_knowledge"),
            })

            manifest_rows.append({
                "sample_id": sample_id,
                "content_sha256": content_sha256,
                "curriculum_stage": "stage2b_rl",
                "source_group": sgroup,
                "raw_source_path": rel_path,
                "raw_id": None,
                "seed_dataset_id": None,
                "synthesis_variant": "rl_prompt",
                "input_mode": "active_workspace" if ws_rel else "passive_inline",
                "task_style": t_style,
                "interaction_turns_bucket": turns_bucket(n_code),
                "code_methods": code_methods,
                "code_syntax_valid": code_valid,
                "prompt_method_hints": prompt_hints,
                "n_code_turns": n_code,
                "n_exec_errors": n_err,
                "has_debug_recovery": recovered,
                "has_unresolved_error": unresolved,
                "has_understand_tag": has_und,
                "tag_protocol_valid": tag_valid,
                "max_seq_bucket": "32k",
                "total_tokens": None,
                "workspace_id": ws_id,
                "workspace_rel_path": ws_rel,
                "workspace_link_status": ws_status,
                "data_formats": data_fmts,
                "upstream_difficulty": None,
                "upstream_quality": None,
                "canonical_ability": [],
                "reward_type": rew_type,
                "has_valid_reward_target": valid_reward,
                "is_prompt_dup": is_dup,
            })

        out_path = OUT_DIR / "stage2b_rl" / f"{sgroup}.parquet"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pylist(out_rows, schema=CANONICAL_SCHEMA), out_path, compression="zstd")
        print(f"Wrote {len(out_rows):,} rows -> {out_path.relative_to(ROOT)}")
        del tbl, rows, out_rows
        gc.collect()

    # 3. Write manifest.parquet and dataset_stats.json
    manifest_tbl = pa.Table.from_pylist(manifest_rows)
    manifest_path = META_DIR / "manifest.parquet"
    pq.write_table(manifest_tbl, manifest_path, compression="zstd")
    print(f"Wrote {len(manifest_rows):,} rows -> {manifest_path.relative_to(ROOT)} ({manifest_path.stat().st_size / 1024 / 1024:.2f} MiB)")

    stats = {
        "total_samples": len(manifest_rows),
        "unique_sample_ids": len({r["sample_id"] for r in manifest_rows}),
        "by_curriculum_stage": dict(Counter(r["curriculum_stage"] for r in manifest_rows)),
        "by_source_group": dict(Counter(r["source_group"] for r in manifest_rows)),
        "by_raw_source_path": dict(Counter(r["raw_source_path"] for r in manifest_rows)),
        "by_task_style": dict(Counter(r["task_style"] for r in manifest_rows)),
        "by_turns_bucket": dict(Counter(r["interaction_turns_bucket"] for r in manifest_rows)),
        "by_workspace_link_status": dict(Counter(r["workspace_link_status"] for r in manifest_rows)),
        "by_reward_type": dict(Counter(r["reward_type"] for r in manifest_rows)),
        "has_debug_recovery": sum(1 for r in manifest_rows if r["has_debug_recovery"]),
        "has_unresolved_error": sum(1 for r in manifest_rows if r["has_unresolved_error"]),
        "has_valid_reward_target": sum(1 for r in manifest_rows if r["has_valid_reward_target"]),
        "is_prompt_dup": sum(1 for r in manifest_rows if r["is_prompt_dup"]),
        "tag_protocol_valid": sum(1 for r in manifest_rows if r["tag_protocol_valid"]),
        "code_methods": dict(Counter(m for r in manifest_rows for m in r["code_methods"])),
        "prompt_method_hints": dict(Counter(h for r in manifest_rows for h in r["prompt_method_hints"])),
        "build_seconds": round(time.time() - t0, 2),
    }
    with open(META_DIR / "dataset_stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    taxonomy = {
        "version": "2.0",
        "orthogonal_dimensions": [
            "curriculum_stage", "task_style", "interaction_turns_bucket",
            "code_methods (AST/import)", "prompt_method_hints (stripped # Instruction)",
            "execution_signals", "data_formats", "reward_type",
        ],
        "ast_method_rules": {k: sorted(v) for k, v in AST_METHOD_RULES.items()},
    }
    with open(META_DIR / "taxonomy.json", "w", encoding="utf-8") as f:
        json.dump(taxonomy, f, ensure_ascii=False, indent=2)

    print(f"Done in {stats['build_seconds']}s.")


if __name__ == "__main__":
    main()
