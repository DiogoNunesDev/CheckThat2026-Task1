"""Write RESULTS.md from the files the run produced, so that no number is copied by hand.

    python experiments/build_results_md.py                    # experiments/RESULTS.template.md -> RESULTS.md
    python experiments/build_results_md.py TEMPLATE OUTPUT

The template is markdown with two kinds of placeholder:
    {{table:NAME}}     a generated table (see TABLES at the end)
    {{KIND:A:B:...}}   one number (see value())

The output is in European Portuguese, like the paper: decimal comma, a true minus sign and
a space between thousands. The numbers come from results/analysis/<split>/analysis.json,
results/metrics, the old metrics and rankings of commit COMMIT, and results/logs/run_all.log,
so run it after run_all.ps1 has finished and both splits have been analysed.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from error_analysis import Clusters, load_claims  # noqa: E402

COMMIT = "5fd9920"
LANGS = ("en", "de", "fr")
SPLITS = ("dev", "test")
SPLIT_PT = {"dev": "dev", "test": "teste"}
MINUS = "\u2212"

NAMES = {
    "A1": "BM25, afirmação original",
    "A2": "mE5-base, afirmação original",
    "A3": "mE5-large, afirmação original",
    "A4": "BGE-M3, afirmação original",
    "A5": "BM25, afirmação traduzida para inglês",
    "A6": "BGE-M3, afirmação traduzida para inglês",
    "A7": "BGE-M3, original + tradução",
    "B1": "BM25, título + resumo (o mesmo que A1)",
    "B1-bge": "BGE-M3, título + resumo (o mesmo que A4)",
    "B1m": "BM25, título + resumo, @menções mantidas",
    "B1m-bge": "BGE-M3, título + resumo, @menções mantidas",
    "B2": "BM25, + autores",
    "B2-bge": "BGE-M3, + autores",
    "B2m": "BM25, + autores, @menções mantidas",
    "B2m-bge": "BGE-M3, + autores, @menções mantidas",
    "B2t": "BM25 com as afirmações de C1, + autores",
    "B2t-bge": "BGE-M3 com as afirmações de C2, + autores",
    "B3": "BM25, + revista",
    "B3-bge": "BGE-M3, + revista",
    "B3m": "BM25, + revista, @menções mantidas",
    "B3m-bge": "BGE-M3, + revista, @menções mantidas",
    "B3t": "BM25 com as afirmações de C1, + revista",
    "B3t-bge": "BGE-M3 com as afirmações de C2, + revista",
    "B4": "BM25, + autores + revista",
    "B4-bge": "BGE-M3, + autores + revista",
    "B4m": "BM25, + autores + revista, @menções mantidas",
    "B4m-bge": "BGE-M3, + autores + revista, @menções mantidas",
    "B4t": "BM25 com as afirmações de C1, + autores + revista",
    "B4t-bge": "BGE-M3 com as afirmações de C2, + autores + revista",
    "C1": "BM25, afirmação traduzida (o mesmo que A5)",
    "C2": "BGE-M3, original + tradução (o mesmo que A7)",
    "C3": "RRF de C1 e C2",
    "C4": "C3 + bge-reranker-v2-m3, consulta bilingue",
    "C4-en": "C3 + bge-reranker-v2-m3, consulta em inglês",
    "C5": "C3 + Qwen3-Reranker-0.6B, consulta bilingue",
    "C5-en": "C3 + Qwen3-Reranker-0.6B, consulta em inglês",
}

QUESTIONS = {
    ("A2", "A1"): "mE5-base vs. BM25 (afirmações originais)",
    ("A3", "A1"): "mE5-large vs. BM25",
    ("A4", "A1"): "BGE-M3 vs. BM25",
    ("A3", "A2"): "mE5-large vs. mE5-base",
    ("A4", "A3"): "BGE-M3 vs. mE5-large",
    ("A5", "A1"): "BM25: afirmação traduzida vs. original",
    ("A6", "A4"): "BGE-M3: afirmação traduzida vs. original",
    ("A7", "A4"): "BGE-M3: original + tradução vs. original",
    ("A7", "A6"): "BGE-M3: original + tradução vs. tradução",
    ("A7", "A5"): "melhor denso (A7) vs. melhor BM25 (A5)",
    ("B2", "B1"): "BM25: + autores",
    ("B3", "B1"): "BM25: + revista",
    ("B4", "B1"): "BM25: + autores + revista",
    ("B2-bge", "B1-bge"): "BGE-M3: + autores",
    ("B3-bge", "B1-bge"): "BGE-M3: + revista",
    ("B4-bge", "B1-bge"): "BGE-M3: + autores + revista",
    ("B1m", "B1"): "BM25, título + resumo: @menções mantidas",
    ("B2m", "B2"): "BM25, + autores: @menções mantidas",
    ("B3m", "B3"): "BM25, + revista: @menções mantidas",
    ("B4m", "B4"): "BM25, + autores + revista: @menções mantidas",
    ("B1m-bge", "B1-bge"): "BGE-M3, título + resumo: @menções mantidas",
    ("B2m-bge", "B2-bge"): "BGE-M3, + autores: @menções mantidas",
    ("B3m-bge", "B3-bge"): "BGE-M3, + revista: @menções mantidas",
    ("B4m-bge", "B4-bge"): "BGE-M3, + autores + revista: @menções mantidas",
    ("B2t", "C1"): "BM25 com afirmações traduzidas: + autores",
    ("B3t", "C1"): "BM25 com afirmações traduzidas: + revista",
    ("B4t", "C1"): "BM25 com afirmações traduzidas: + autores + revista",
    ("B2t-bge", "C2"): "BGE-M3 com original + tradução: + autores",
    ("B3t-bge", "C2"): "BGE-M3 com original + tradução: + revista",
    ("B4t-bge", "C2"): "BGE-M3 com original + tradução: + autores + revista",
    ("C3", "C1"): "fusão vs. a sua entrada BM25",
    ("C3", "C2"): "fusão vs. a sua entrada densa",
    ("C4", "C3"): "bge-reranker (consulta bilingue) vs. sem reordenação",
    ("C5", "C3"): "Qwen3 (consulta bilingue) vs. sem reordenação",
    ("C5", "C4"): "Qwen3 vs. bge-reranker, ambos com consulta bilingue",
    ("C4-en", "C4"): "bge-reranker: consulta em inglês vs. bilingue",
    ("C5-en", "C5"): "Qwen3: consulta em inglês vs. bilingue",
    ("C4-en", "C3"): "bge-reranker (consulta em inglês) vs. sem reordenação (acrescentada depois dos resultados)",
    ("C5", "C4-en"): "Qwen3 (bilingue) vs. bge-reranker (inglês) (acrescentada depois dos resultados)",
}

DELTA_LABELS = {
    "+ autores": "+ autores",
    "+ revista": "+ revista",
    "+ autores + revista": "+ autores + revista",
    "+ autores (com MT)": "+ autores, com as afirmações de C1/C2",
    "+ revista (com MT)": "+ revista, com as afirmações de C1/C2",
    "+ aut. + rev. (com MT)": "+ autores + revista, com as afirmações de C1/C2",
    "@ mantidas": "@menções mantidas (título + resumo)",
    "@ mantidas (+ aut. + rev.)": "@menções mantidas (+ autores + revista)",
}

CUES = {
    "venue": "a afirmação nomeia a revista do artigo certo",
    "venue_with_mentions": "o mesmo, com as @menções mantidas como palavras",
    "authors": "a afirmação nomeia um autor ou uma instituição do artigo certo",
    "authors_with_mentions": "o mesmo, com as @menções mantidas como palavras",
}

RESTART_REASONS = {
    "with the reviewed code (tie-break, checkpoints, B2t-B4t, test C4-en/C5-en)":
        "com o código revisto (desempates, checkpoints, B2t–B4t, C4-en/C5-en no teste)",
    "after fixing the GPU memory leak (models now leave the GPU when unloaded)":
        "depois de corrigida a fuga de memória da GPU (os modelos passam a sair da GPU quando são descarregados)",
    "with a GPU memory cap (the first stage was spilling into shared memory)":
        "com um limite de memória na GPU (a primeira fase estava a transbordar para a memória partilhada)",
}

WEEKDAYS = ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")
MONTHS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")


# ------------------------------------------------------- Portuguese number format

def num(x, digits=4):
    if round(x, digits) == 0:
        x = 0.0  # never "−0,0000"
    return f"{x:.{digits}f}".replace("-", MINUS).replace(".", ",")


def f4(x):
    return num(x, 4)


def f3(x):
    return num(x, 3)


def signed(x, digits=4):
    if round(x, digits) == 0:
        return num(0.0, digits)  # a zero has no sign
    return f"{x:+.{digits}f}".replace("-", MINUS).replace(".", ",")


def integer(n):
    """An integer with a space between thousands, as in the paper drafts (1 074, 10 000)."""
    return f"{int(n):,}".replace(",", " ")


def percent(part, total=1.0, digits=1):
    return f"{100 * part / total:.{digits}f}%".replace(".", ",")


def dash(bucket):
    """A bucket of ranks with an en dash, as in the prose: 2-5 becomes 2–5."""
    return bucket.replace("-", "–")


def pvalue(p):
    return f"{p:.4f}".replace(".", ",")


def stamp(when):
    return f"{WEEKDAYS[when.weekday()]} {when.day:02d} {MONTHS[when.month - 1]} {when:%H:%M:%S}"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


A = {split: read_json(ROOT / "results" / "analysis" / split / "analysis.json") for split in SPLITS}


def metrics(split, name):
    folder = ROOT / "results" / "metrics" if split == "dev" else ROOT / "results" / "metrics" / "test"
    return read_json(folder / f"{name}.json")


SIG = {}
for split in SPLITS:
    for family, rows in A[split]["significance"].items():
        for row in rows:
            SIG[(split, family, row["system"], row["baseline"])] = row


def mean_of(split, name):
    return A[split]["systems"][name]["ci"]["macro"]["mean"]


def mrr_of(split, name, language):
    return A[split]["systems"][name]["by_language"][language]["mrr"]


# ------------------------------------------------------------------ leaderboard

def leaderboard():
    rows = []
    for line in (ROOT / "paper" / "leaderboard.md").read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\| (\d+) \| (.+?) \| (\S+) \| (\S+) \| (\S+) \| (\S+) \|$", line)
        if match:
            number = lambda text: float(text.replace("−", "-"))  # noqa: E731
            rows.append({
                "rank": int(match.group(1)), "team": match.group(2), "mean": number(match.group(3)),
                "de": number(match.group(4)), "en": number(match.group(5)), "fr": number(match.group(6)),
            })
    return rows


BOARD = leaderboard()


def board_rank(score, key):
    """The rank a score would have: one more than the teams with a valid, higher score."""
    return 1 + sum(1 for row in BOARD if row[key] >= 0 and row[key] > score)


def neighbours(score):
    above = [row for row in BOARD if row["mean"] > score]
    below = [row for row in BOARD if 0 <= row["mean"] < score]
    up = min(above, key=lambda row: row["mean"]) if above else None
    down = max(below, key=lambda row: row["mean"]) if below else None
    return up, down


# --------------------------------------------- before vs. after the audit (dev)

def git(*args):
    shown = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8")
    return shown.stdout if shown.returncode == 0 else None


def old_vs_new():
    claims = load_claims("dev")
    order = sorted(claims)
    clusters = Clusters(claims, order)
    rows = []
    for name in ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "B1", "B1-bge", "B2", "B2-bge", "B3", "B3-bge",
                 "B4", "B4-bge", "C1", "C2", "C3", "C4", "C5"]:
        old_metrics = git("show", f"{COMMIT}:results/metrics/{name}.json")
        old_ranking = git("show", f"{COMMIT}:results/rankings/{name}.jsonl")
        if old_metrics is None or old_ranking is None:
            continue
        old_metrics = json.loads(old_metrics)
        new_metrics = metrics("dev", name)
        old_rank = {row["id"]: row["rank"] for row in map(json.loads, old_ranking.splitlines()) if row}
        new_rank = {row["id"]: row["rank"] for row in map(json.loads, (ROOT / "results" / "rankings" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()) if row}
        rr = lambda ranks: np.array([1 / ranks[i] if ranks.get(i) else 0.0 for i in order])  # noqa: E731
        before, after = rr(old_rank), rr(new_rank)
        delta, p = clusters.permutation_test(after, before)
        rows.append({
            "name": name,
            "before": old_metrics["mean"]["mrr"],
            "after": new_metrics["mean"]["mrr"],
            "by_language": {language: new_metrics["by_language"][language]["mrr"] - old_metrics["by_language"][language]["mrr"] for language in LANGS},
            "better": int(np.sum(after > before)),
            "worse": int(np.sum(after < before)),
            "delta": delta,
            "p": p,
        })
    return rows


OLD_NEW = old_vs_new()


# -------------------------------------------------------------------- run log

def run_log():
    from datetime import datetime

    lines = (ROOT / "results" / "logs" / "run_all.log").read_text(encoding="utf-8", errors="replace").splitlines()
    pattern = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (START|DONE|RESTART|ALL DONE)(.*)$")
    events, reranks, current = [], {}, None
    for line in lines:
        match = pattern.match(line)
        if match:
            events.append((datetime.strptime(match.group(1), "%Y-%m-%d %H:%M:%S"), match.group(2), match.group(3).strip()))
        header = re.match(r"^\[(dev|test)\] (\S+)$", line)
        if header:
            current = f"{header.group(1)} {header.group(2)}"
        progress = re.match(r"^\s+(\d+)/(\d+) claims, ([\d.]+) min", line)
        if progress and current:
            reranks[current] = (int(progress.group(2)), float(progress.group(3)))
    return events, reranks


EVENTS, RERANKS = run_log()


def duration(seconds):
    seconds = int(round(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    if hours:
        return f"{hours} h {minutes:02d} min"
    return f"{minutes} min {seconds:02d} s" if minutes else f"{seconds} s"


def split_run(run):
    split, name = run.split(" ", 1)
    return f"{SPLIT_PT[split]} {name}"


# ----------------------------------------------------------------------- tables

def table_results(split):
    out = ["| ID | Sistema | EN | DE | FR | **Média (oficial)** | IC 95% da média | R@5 | nDCG@5 |",
           "|---|---|---:|---:|---:|---:|---|---:|---:|"]
    for name, row in A[split]["systems"].items():
        by, ci = row["by_language"], row["ci"]["macro"]
        recall = np.mean([by[language]["recall"] for language in LANGS])
        ndcg = np.mean([by[language]["ndcg"] for language in LANGS])
        out.append(f"| {name} | {NAMES[name]} | {f4(by['en']['mrr'])} | {f4(by['de']['mrr'])} | {f4(by['fr']['mrr'])} | "
                   f"**{f4(ci['mean'])}** | [{f3(ci['low'])}; {f3(ci['high'])}] | {f4(recall)} | {f4(ndcg)} |")
    return "\n".join(out)


def table_dev_vs_test():
    out = ["| ID | Sistema | Dev | Teste | Teste − dev |", "|---|---|---:|---:|---:|"]
    for name in A["dev"]["systems"]:
        dev, test = mean_of("dev", name), mean_of("test", name)
        out.append(f"| {name} | {NAMES[name]} | {f4(dev)} | {f4(test)} | {signed(test - dev)} |")
    return "\n".join(out)


def table_ci(split):
    out = ["| ID | EN [IC 95%] | DE [IC 95%] | FR [IC 95%] |", "|---|---|---|---|"]
    for name, row in A[split]["systems"].items():
        cells = [f"{f4(row['ci'][language]['mean'])} [{f3(row['ci'][language]['low'])}; {f3(row['ci'][language]['high'])}]" for language in LANGS]
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def table_recall_detail(split):
    out = ["| ID | R@5 EN | R@5 DE | R@5 FR | nDCG@5 EN | nDCG@5 DE | nDCG@5 FR |", "|---|---:|---:|---:|---:|---:|---:|"]
    for name, row in A[split]["systems"].items():
        by = row["by_language"]
        out.append(f"| {name} | " + " | ".join(f4(by[language]["recall"]) for language in LANGS) + " | "
                   + " | ".join(f4(by[language]["ndcg"]) for language in LANGS) + " |")
    return "\n".join(out)


def table_significance(family):
    out = ["| Comparação | O que testa | Δ dev | p dev | p dev (Holm) | Δ teste | p teste | p teste (Holm) |",
           "|---|---|---:|---:|---:|---:|---:|---:|"]
    holm = lambda row: f"**{pvalue(row['p_holm'])}**" if row["p_holm"] < 0.05 else pvalue(row["p_holm"])  # noqa: E731
    for row in A["dev"]["significance"][family]:
        key = (row["system"], row["baseline"])
        test = SIG[("test", family, *key)]
        out.append(f"| {key[0]} vs. {key[1]} | {QUESTIONS[key]} | {signed(row['delta'])} | {pvalue(row['p'])} | {holm(row)} | "
                   f"{signed(test['delta'])} | {pvalue(test['p'])} | {holm(test)} |")
    return "\n".join(out)


def table_metadata_deltas():
    out = ["| Alteração | BM25: sistemas | BM25 dev: Δ [IC 95%] | BM25 teste: Δ [IC 95%] | BGE-M3: sistemas | BGE-M3 dev: Δ [IC 95%] | BGE-M3 teste: Δ [IC 95%] |",
           "|---|---|---:|---:|---|---:|---:|"]
    cell = lambda row: f"{signed(row['delta'])} [{signed(row['low'])}; {signed(row['high'])}]"  # noqa: E731
    dev, test = A["dev"]["metadata_deltas"], A["test"]["metadata_deltas"]
    for k, bm25 in enumerate(dev["BM25"]):
        bge = dev["BGE-M3"][k]
        out.append(f"| {DELTA_LABELS.get(bm25['label'], bm25['label'])} | {bm25['system']} vs. {bm25['baseline']} | {cell(bm25)} | {cell(test['BM25'][k])} | "
                   f"{bge['system']} vs. {bge['baseline']} | {cell(bge)} | {cell(test['BGE-M3'][k])} |")
    return "\n".join(out)


def table_overlap(split):
    overlap = A[split]["overlap"]
    parts = []
    for language in LANGS:
        info = overlap["quartiles"][language]
        edges = "; ".join(num(edge, 2) for edge in info["edges"])
        sizes = "; ".join(integer(size) for size in info["sizes"])
        parts.append(f"**{language.upper()}** ({SPLIT_PT[split]}): limites dos quartis {edges}; sobreposição mediana {num(info['median_overlap'], 2)}; afirmações por quartil {sizes}.")
        rows = ["| Sistema | Q1 (menor sobreposição) | Q2 | Q3 | Q4 (maior sobreposição) | ρ de Spearman |", "|---|---:|---:|---:|---:|---:|"]
        for name, values in overlap["mrr"].items():
            if language in values:
                rho = overlap["spearman"][name][language]
                rows.append(f"| {name} — {NAMES[name]} | " + " | ".join(f3(v) for v in values[language]) + f" | {'–' if rho is None else signed(rho, 3)} |")
        parts.append("\n".join(rows))
    return "\n\n".join(parts)


def table_complementarity(split):
    parts = []
    for pair, rows in A[split]["complementarity"].items():
        first, second = pair.split(" vs ")
        out = [f"**{first} vs. {second}** ({SPLIT_PT[split]}): afirmações com o artigo certo no top 5 dos dois sistemas, de um só, ou de nenhum; o oráculo fica com o melhor dos dois em cada afirmação.", "",
               f"| Idioma | ambos | só {first} | só {second} | nenhum | MRR@5 {first} | MRR@5 {second} | MRR@5 do oráculo |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for language, row in rows.items():
            out.append(f"| {language} | {integer(row['both'])} | {integer(row[f'only_{first}'])} | {integer(row[f'only_{second}'])} | {integer(row['neither'])} | "
                       f"{f4(row[f'mrr_{first}'])} | {f4(row[f'mrr_{second}'])} | {f4(row['oracle_mrr'])} |")
        parts.append("\n".join(out))
    return "\n\n".join(parts)


def table_cue_counts():
    out = ["| Split | Idioma | Afirmações | Nomeia a revista | Nomeia a revista (@menções mantidas) | Nomeia autor/instituição | Nomeia autor/instituição (@menções mantidas) |",
           "|---|---|---:|---:|---:|---:|---:|"]
    keys = ("venue", "venue_with_mentions", "authors", "authors_with_mentions")
    for split in SPLITS:
        counts = A[split]["metadata"]["counts"]
        total = {key: 0 for key in ("n", *keys)}
        for language in LANGS:
            row = counts[language]
            for key in total:
                total[key] += row[key]
            cells = " | ".join(f"{integer(row[key])} ({percent(row[key], row['n'])})" for key in keys)
            out.append(f"| {SPLIT_PT[split]} | {language} | {integer(row['n'])} | {cells} |")
        cells = " | ".join(f"{integer(total[key])} ({percent(total[key], total['n'])})" for key in keys)
        out.append(f"| {SPLIT_PT[split]} | **todos** | {integer(total['n'])} | {cells} |")
    return "\n".join(out)


def table_cue_subsets(split):
    parts = []
    for cue, info in A[split]["metadata"]["subsets"].items():
        by = ", ".join(f"{language} {integer(count)}" for language, count in info["n_with_by_language"].items())
        out = [f"**Pista `{cue}`** ({SPLIT_PT[split]}) — {CUES[cue]}: {integer(info['n_with'])} afirmações com a pista ({by}) e {integer(info['n_without'])} sem ela.", "",
               "| Sistema | todos: com | todos: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for name, values in info["mrr"].items():
            cells = " | ".join(f"{f4(values['by_language'][language]['with'])} | {f4(values['by_language'][language]['without'])}" for language in LANGS)
            out.append(f"| {name} — {NAMES[name]} | {f4(values['with'])} | {f4(values['without'])} | {cells} |")
        parts.append("\n".join(out))
    return "\n\n".join(parts)


def table_truncation():
    trunc = A["dev"]["truncation"]
    assert trunc == A["test"]["truncation"], "the truncation analysis covers the whole collection"
    fields = {"B1": "título + resumo", "B2": "título + resumo + autores", "B3": "título + resumo + revista", "B4": "título + resumo + autores + revista"}
    out = ["| Texto do artigo | Campos | Mediana de tokens | Artigos com mais de 512 tokens | Autores nunca lidos | Revista nunca lida |", "|---|---|---:|---:|---:|---:|"]
    for block, row in trunc.items():
        authors = percent(row["authors_cut"]) if "authors_cut" in row else "–"
        venue = percent(row["venue_cut"]) if "venue_cut" in row else "–"
        out.append(f"| {block} | {fields[block]} | {row['median_tokens']:.0f} | {percent(row['over_512'])} | {authors} | {venue} |")
    return "\n".join(out)


DEPTHS = ("1", "2", "3", "5", "10", "20", "30", "50", "100")


def table_recall(split):
    out = ["| Sistema | " + " | ".join(f"@{d}" for d in DEPTHS) + " |", "|---|" + "---:|" * len(DEPTHS)]
    for name, rows in A[split]["reranking"]["recall_at"].items():
        out.append(f"| {name} | " + " | ".join(f3(rows["macro"][d]) for d in DEPTHS) + " |")
    return "\n".join(out)


def table_recall_by_language(split):
    out = ["| Sistema | Idioma | " + " | ".join(f"@{d}" for d in DEPTHS) + " |", "|---|---|" + "---:|" * len(DEPTHS)]
    for name, rows in A[split]["reranking"]["recall_at"].items():
        for language in LANGS:
            out.append(f"| {name} | {language} | " + " | ".join(f3(rows[language][d]) for d in DEPTHS) + " |")
    return "\n".join(out)


def table_failures():
    out = ["| Split | Reranker | Artigo certo fora do top 5 | …porque está fora dos 100 candidatos de C3 | …embora esteja entre eles |", "|---|---|---:|---:|---:|"]
    for split in SPLITS:
        for name, row in A[split]["reranking"]["failures"].items():
            out.append(f"| {SPLIT_PT[split]} | {name} | {integer(row['misses'])} | {integer(row['gold_not_in_candidates'])} | {integer(row['gold_in_candidates_ranked_below_5'])} |")
    return "\n".join(out)


def table_wins():
    out = ["| Split | Reranker | Idioma | RR melhor do que em C3 | igual | pior |", "|---|---|---|---:|---:|---:|"]
    for split in SPLITS:
        for name, info in A[split]["reranking"]["transitions"].items():
            for language, row in info["wins"].items():
                out.append(f"| {SPLIT_PT[split]} | {name} | {language} | {integer(row['better'])} | {integer(row['same'])} | {integer(row['worse'])} |")
    return "\n".join(out)


def table_transitions(split):
    parts = []
    for name, info in A[split]["reranking"]["transitions"].items():
        buckets = list(info["matrix"])
        out = [f"**C3 → {name}** ({SPLIT_PT[split]}). Linhas: posição do artigo certo em C3; colunas: posição depois da reordenação.", "",
               "| Posição em C3 | " + " | ".join(dash(b) for b in buckets) + " |", "|---|" + "---:|" * len(buckets)]
        for before, row in info["matrix"].items():
            out.append(f"| {dash(before)} | " + " | ".join(integer(row[after]) for after in buckets) + " |")
        parts.append("\n".join(out))
    return "\n\n".join(parts)


def table_query_language():
    out = ["| Split | Idioma | C4 (bilingue) | C4-en (inglês) | Δ | C5 (bilingue) | C5-en (inglês) | Δ |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for split in SPLITS:
        for language in LANGS + ("mean",):
            get = (lambda name: mean_of(split, name)) if language == "mean" else (lambda name: mrr_of(split, name, language))  # noqa: E731,B023
            c4, c4en, c5, c5en = get("C4"), get("C4-en"), get("C5"), get("C5-en")
            label = "**média**" if language == "mean" else language
            out.append(f"| {SPLIT_PT[split]} | {label} | {f4(c4)} | {f4(c4en)} | {signed(c4en - c4)} | {f4(c5)} | {f4(c5en)} | {signed(c5en - c5)} |")
    return "\n".join(out)


def table_reranker_gain():
    out = ["| Split | Idioma | C3 | C4 − C3 | C4-en − C3 | C5 − C3 | C5-en − C3 |", "|---|---|---:|---:|---:|---:|---:|"]
    for split in SPLITS:
        for language in LANGS + ("mean",):
            get = (lambda name: mean_of(split, name)) if language == "mean" else (lambda name: mrr_of(split, name, language))  # noqa: E731,B023
            base = get("C3")
            label = "**média**" if language == "mean" else language
            out.append(f"| {SPLIT_PT[split]} | {label} | {f4(base)} | " + " | ".join(signed(get(name) - base) for name in ("C4", "C4-en", "C5", "C5-en")) + " |")
    return "\n".join(out)


def table_leaderboard():
    out = ["| Sistema | Média | Posição pela média | De (posição) | En (posição) | Fr (posição) | Equipa logo acima | Equipa logo abaixo |", "|---|---:|---:|---|---|---|---|---|"]
    for name in ("C5", "C5-en", "C4-en", "C3", "C2", "C1", "C4", "A1"):
        mean = mean_of("test", name)
        up, down = neighbours(mean)
        lang = lambda language: f"{f4(mrr_of('test', name, language))} ({board_rank(mrr_of('test', name, language), language)}.ª)"  # noqa: E731,B023
        team = lambda row: f"{row['team']} ({f4(row['mean'])})" if row else "–"  # noqa: E731
        out.append(f"| {name} | {f4(mean)} | {board_rank(mean, 'mean')}.ª | {lang('de')} | {lang('en')} | {lang('fr')} | {team(up)} | {team(down)} |")
    return "\n".join(out)


def table_old_new():
    out = ["| ID | Antes (commit 5fd9920) | Depois | Δ média | Δ EN | Δ DE | Δ FR | Afirmações melhores | Afirmações piores | p (permutação emparelhada) |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in OLD_NEW:
        out.append(f"| {row['name']} | {f4(row['before'])} | {f4(row['after'])} | {signed(row['after'] - row['before'])} | "
                   + " | ".join(signed(row["by_language"][language]) for language in LANGS)
                   + f" | {integer(row['better'])} | {integer(row['worse'])} | {pvalue(row['p'])} |")
    return "\n".join(out)


def table_timeline():
    out = ["| Etapa | Início | Fim | Duração |", "|---|---|---|---:|"]
    starts = {}
    for when, kind, what in EVENTS:
        if kind == "START":
            starts[what] = when
        elif kind == "DONE":
            key = re.sub(r" \(exit \d+\)$", "", what)
            if key in starts:
                begin = starts.pop(key)
                out.append(f"| `{key}` | {stamp(begin)} | {stamp(when)} | {duration((when - begin).total_seconds())} |")
    return "\n".join(out)


def table_restarts():
    out = ["| Quando | Porquê |", "|---|---|"]
    for when, kind, what in EVENTS:
        if kind == "RESTART":
            out.append(f"| {stamp(when)} | {RESTART_REASONS.get(what, what)} |")
    return "\n".join(out)


def table_throughput():
    out = ["| Execução | Afirmações reordenadas | Pares (afirmações × 100) | Minutos | Pares por segundo |", "|---|---:|---:|---:|---:|"]
    for run in ("dev C5", "test C5", "dev C4", "test C4", "dev C4-en", "test C4-en", "dev C5-en", "test C5-en"):
        claims, minutes = RERANKS[run]
        out.append(f"| {split_run(run)} | {integer(claims)} | {integer(claims * 100)} | {num(minutes, 1)} | {num(claims * 100 / (minutes * 60), 1)} |")
    return "\n".join(out)


def table_tests():
    out = ["| Ficheiro | Testes |", "|---|---|"]
    total = 0
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        names = re.findall(r"^\s+def (test_\w+)\(", path.read_text(encoding="utf-8"), re.M)
        total += len(names)
        out.append(f"| `{path.relative_to(ROOT).as_posix()}` | " + ", ".join(f"`{n}`" for n in names) + " |")
    out.append(f"| **total** | **{total}** |")
    return "\n".join(out)


def table_data():
    out = ["| Split | EN | DE | FR | Total |", "|---|---:|---:|---:|---:|"]
    for split in SPLITS:
        counts = [metrics(split, "A1")["by_language"][language]["n"] for language in LANGS]
        out.append(f"| {SPLIT_PT[split]} | " + " | ".join(integer(c) for c in counts) + f" | {integer(sum(counts))} |")
    return "\n".join(out)


TABLES = {
    "data": table_data,
    "results_test": lambda: table_results("test"),
    "results_dev": lambda: table_results("dev"),
    "dev_vs_test": table_dev_vs_test,
    "ci_dev": lambda: table_ci("dev"),
    "ci_test": lambda: table_ci("test"),
    "recall_detail_dev": lambda: table_recall_detail("dev"),
    "recall_detail_test": lambda: table_recall_detail("test"),
    "sig_PI1": lambda: table_significance("PI1"),
    "sig_PI2": lambda: table_significance("PI2"),
    "sig_PI2_at": lambda: table_significance("PI2 @"),
    "sig_PI2_MT": lambda: table_significance("PI2 MT"),
    "sig_PI3": lambda: table_significance("PI3"),
    "metadata_deltas": table_metadata_deltas,
    "overlap_dev": lambda: table_overlap("dev"),
    "overlap_test": lambda: table_overlap("test"),
    "complementarity_dev": lambda: table_complementarity("dev"),
    "complementarity_test": lambda: table_complementarity("test"),
    "cue_counts": table_cue_counts,
    "cue_subsets_dev": lambda: table_cue_subsets("dev"),
    "cue_subsets_test": lambda: table_cue_subsets("test"),
    "truncation": table_truncation,
    "recall_dev": lambda: table_recall("dev"),
    "recall_test": lambda: table_recall("test"),
    "recall_by_language_dev": lambda: table_recall_by_language("dev"),
    "recall_by_language_test": lambda: table_recall_by_language("test"),
    "failures": table_failures,
    "wins": table_wins,
    "transitions_dev": lambda: table_transitions("dev"),
    "transitions_test": lambda: table_transitions("test"),
    "query_language": table_query_language,
    "reranker_gain": table_reranker_gain,
    "leaderboard": table_leaderboard,
    "old_new": table_old_new,
    "timeline": table_timeline,
    "restarts": table_restarts,
    "throughput": table_throughput,
    "tests": table_tests,
}


def value(kind, args):
    a = args.split(":")
    if kind == "mean":  # mean:split:system
        return f4(mean_of(a[0], a[1]))
    if kind == "mrr":  # mrr:split:system:language
        return f4(mrr_of(a[0], a[1], a[2]))
    if kind == "ci":  # ci:split:system
        ci = A[a[0]]["systems"][a[1]]["ci"]["macro"]
        return f"[{f3(ci['low'])}; {f3(ci['high'])}]"
    if kind in ("d", "p", "ph"):  # d:split:family:system:baseline  (p, ph: p-value, Holm p-value)
        row = SIG[(a[0], a[1], a[2], a[3])]
        return signed(row["delta"]) if kind == "d" else pvalue(row["p" if kind == "p" else "p_holm"])
    if kind == "dm":  # dm:split:first:second  difference of the official means
        return signed(mean_of(a[0], a[1]) - mean_of(a[0], a[2]))
    if kind == "dl":  # dl:split:first:second:language
        return signed(mrr_of(a[0], a[1], a[3]) - mrr_of(a[0], a[2], a[3]))
    if kind == "rec":  # rec:split:system:depth  (mean of the languages)
        return f3(A[a[0]]["reranking"]["recall_at"][a[1]]["macro"][a[2]])
    if kind == "rank":  # rank:system  rank on the test leaderboard, by the mean
        return str(board_rank(mean_of("test", a[0]), "mean"))
    if kind == "n":  # n:split:language
        return integer(metrics(a[0], "A1")["by_language"][a[1]]["n"])
    if kind == "old":  # old:system:before|after|better|worse|p|delta
        row = next(row for row in OLD_NEW if row["name"] == a[0])
        field = a[1]
        if field in ("before", "after"):
            return f4(row[field])
        if field == "delta":
            return signed(row["after"] - row["before"])
        if field == "p":
            return pvalue(row["p"])
        return integer(row[field])
    if kind == "q":  # q:split:system:language:quartile (1-4)
        return f3(A[a[0]]["overlap"]["mrr"][a[1]][a[2]][int(a[3]) - 1])
    if kind == "rho":  # rho:split:system:language
        return signed(A[a[0]]["overlap"]["spearman"][a[1]][a[2]], 3)
    if kind == "fail":  # fail:split:system:misses|gold_not_in_candidates|gold_in_candidates_ranked_below_5
        return integer(A[a[0]]["reranking"]["failures"][a[1]][a[2]])
    if kind == "cue":  # cue:split:cue  claims with the cue, and their share
        info = A[a[0]]["metadata"]["subsets"][a[1]]
        total = info["n_with"] + info["n_without"]
        return f"{integer(info['n_with'])} de {integer(total)} ({percent(info['n_with'], total)})"
    if kind == "tr":  # tr:split:system:before:after
        return integer(A[a[0]]["reranking"]["transitions"][a[1]]["matrix"][a[2]][a[3]])
    if kind == "comp":  # comp:split:pair:language:field  (pair written as C1-C2)
        return integer(A[a[0]]["complementarity"][a[1].replace("-", " vs ")][a[2]][a[3]])
    if kind == "compf":  # the same, as a score
        return f4(A[a[0]]["complementarity"][a[1].replace("-", " vs ")][a[2]][a[3]])
    if kind == "sub":  # sub:split:cue:system:with|without
        return f4(A[a[0]]["metadata"]["subsets"][a[1]]["mrr"][a[2]][a[3]])
    if kind == "runtime":  # runtime:all  from the first start after the last restart to ALL DONE
        restart = max(when for when, event, _ in EVENTS if event == "RESTART")
        begin = min(when for when, event, _ in EVENTS if event == "START" and when >= restart)
        end = next(when for when, event, _ in EVENTS if event == "ALL DONE")
        return duration((end - begin).total_seconds())
    if kind == "gitstat":  # gitstat:files|insertions|deletions  of the files that existed at COMMIT
        text = git("diff", "--shortstat", "--diff-filter=M", COMMIT, "--", "src", "tests", "paper", "experiments", "README.md", "requirements.txt", ".gitignore") or ""
        numbers = {key: int(n) for n, key in re.findall(r"(\d+) (file|insertion|deletion)", text)}
        return integer(numbers.get({"files": "file", "insertions": "insertion", "deletions": "deletion"}[a[0]], 0))
    if kind == "numstat":  # numstat:path  lines added to one file since COMMIT
        text = git("diff", "--numstat", COMMIT, "--", a[0]) or "0"
        return integer(int(text.split()[0]))
    raise KeyError(f"{kind}:{args}")


def render(template):
    template = re.sub(r"\{\{table:(\w+)\}\}", lambda m: TABLES[m.group(1)](), template)
    return re.sub(r"\{\{(\w+):([^}]+)\}\}", lambda m: value(m.group(1), m.group(2)), template)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Write RESULTS.md from the results of the run.")
    parser.add_argument("template", nargs="?", type=Path, default=ROOT / "experiments" / "RESULTS.template.md")
    parser.add_argument("output", nargs="?", type=Path, default=ROOT / "RESULTS.md")
    args = parser.parse_args()
    text = render(args.template.read_text(encoding="utf-8"))
    left = re.findall(r"\{\{[^}]*\}\}", text)
    assert not left, f"unresolved placeholders: {left}"
    args.output.write_text(text, encoding="utf-8")
    print(f"wrote {args.output}: {len(text.splitlines())} lines")
