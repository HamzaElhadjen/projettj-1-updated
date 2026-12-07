"""Statistiques, tests appariés, tableaux CSV et figures de résultats."""

from __future__ import annotations

import csv
import os
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

os.environ.setdefault(
    "MPLCONFIGDIR",
    str(Path(tempfile.gettempdir()) / "thj-projet1-cours-matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import wilcoxon, friedmanchisquare

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
sys.path.insert(0, str(ROOT))


def read_csv(name):
    with (RESULTS / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def write_csv(name, rows, fields):
    with (RESULTS / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def mean_std(values): 
    values = np.asarray(values, dtype=float)
    return (float(np.mean(values)),
            float(np.std(values, ddof=1)) if len(values) > 1 else 0.0)


def summarize_runs(rows, output_name): 
    groups = defaultdict(list)
    for row in rows:
        groups[(row["problem"], row["algorithm"])].append(row)
    summary = []
    for (problem, algorithm), items in sorted(groups.items()):
        bests = [float(item["best"]) for item in items]
        times = [float(item["seconds"]) for item in items]
        successes = [int(item["success"]) for item in items]
        hits = [float(item["evals_to_target"]) for item in items
                if item["evals_to_target"] not in ("", "nan", "NaN")]
        best_mean, best_std = mean_std(bests)
        best_median = float(np.median(bests))
        time_mean, time_std = mean_std(times)
        hit_mean, hit_std = mean_std(hits) if hits else (float("nan"), float("nan"))
        strict_successes = (sum(value <= 10.0 for value in bests)
                            if problem == "rosenbrock" else "")
        summary.append({
            "problem": problem, "algorithm": algorithm, "n": len(items),
            "best_value_min": min(bests), "best_value_mean": best_mean,
            "best_value_median": best_median, "best_value_std": best_std,
            "success_rate": float(np.mean(successes)),
            "successes": sum(successes), "evals_to_target_mean_successful": hit_mean,
            "evals_to_target_std_successful": hit_std, "n_successful": len(hits),
            "strict_successes_posthoc_f_le_10": strict_successes,
            "seconds_mean": time_mean, "seconds_std": time_std,
        })
    fields = list(summary[0]) if summary else []
    write_csv(output_name, summary, fields)
    return summary


def holm_adjust(p_values):
    """Correction de Holm pour un ensemble de tests."""
    count = len(p_values)
    order = np.argsort(p_values)
    adjusted = np.empty(count, dtype=float)
    running = 0.0
    for rank, index in enumerate(order):
        value = min(1.0, (count - rank) * p_values[index])
        running = max(running, value)
        adjusted[index] = running
    return adjusted


def paired_tests(rows, output_name="wilcoxon.csv"):
    by_key = {(row["problem"], row["algorithm"], int(row["seed"])): float(row["best"])
              for row in rows}
    raw = []
    for problem in sorted(set(row["problem"] for row in rows)):
        for baseline in ("fixed", "roulette"):
            seeds = sorted(seed for p, alg, seed in by_key
                           if p == problem and alg == "game"
                           and (problem, baseline, seed) in by_key)
            game = [by_key[(problem, "game", seed)] for seed in seeds]
            reference = [by_key[(problem, baseline, seed)] for seed in seeds]
            differences = np.asarray(game) - np.asarray(reference)
            if not len(seeds):
                p_value = float("nan")
                statistic = float("nan")
            elif np.allclose(differences, 0.0):
                p_value = 1.0
                statistic = 0.0
            else:
                test = wilcoxon(game, reference, alternative="two-sided",
                                zero_method="pratt", method="auto")
                p_value = float(test.pvalue)
                statistic = float(test.statistic)
            a12 = (float(np.mean((np.asarray(game) < np.asarray(reference)).astype(float)
                                + 0.5 * (np.asarray(game) == np.asarray(reference))))
                   if len(seeds) else float("nan"))
            raw.append({
                "problem": problem, "comparison": "game_vs_" + baseline,
                "n_pairs": len(seeds), "wilcoxon_statistic": statistic,
                "p_raw": p_value,
                "median_paired_difference_game_minus_reference":
                    float(np.median(differences)) if len(differences) else float("nan"),
                "A12_game_better_lower_is_better": a12,
            })
    valid_indexes = [i for i, row in enumerate(raw) if np.isfinite(row["p_raw"])]
    adjusted = holm_adjust([raw[i]["p_raw"] for i in valid_indexes])
    for i, row in enumerate(raw):
        row["p_holm"] = float("nan")
        row["significant_holm_alpha_0_05"] = ""
    for i, value in zip(valid_indexes, adjusted):
        raw[i]["p_holm"] = float(value)
        raw[i]["significant_holm_alpha_0_05"] = int(value < 0.05)
    write_csv(output_name, raw, list(raw[0]) if raw else [])
    return raw


def paired_ablation_tests(rows, output_name="ablation_wilcoxon.csv"):
    """Teste game contre game_legacy, avec Holm dans cette famille de 4 tests."""
    by_key = {(row["problem"], row["algorithm"], int(row["seed"])):
              float(row["best"]) for row in rows}
    results = []
    problems = sorted({row["problem"] for row in rows})
    for problem in problems:
        seeds = sorted(seed for p, algorithm, seed in by_key
                       if p == problem and algorithm == "game"
                       and (problem, "game_legacy", seed) in by_key)
        corrected = np.asarray([by_key[(problem, "game", seed)] for seed in seeds])
        legacy = np.asarray([by_key[(problem, "game_legacy", seed)] for seed in seeds])
        differences = corrected - legacy
        if not seeds or np.allclose(differences, 0.0):
            statistic, p_value = 0.0, 1.0
        else:
            test = wilcoxon(corrected, legacy, alternative="two-sided",
                            zero_method="pratt", method="auto")
            statistic, p_value = float(test.statistic), float(test.pvalue)
        results.append({
            "problem": problem, "comparison": "game_vs_game_legacy",
            "n_pairs": len(seeds), "wilcoxon_statistic": statistic,
            "p_raw": p_value,
            "median_paired_difference_game_minus_legacy":
                float(np.median(differences)) if len(seeds) else float("nan"),
        })
    adjusted = holm_adjust([row["p_raw"] for row in results]) if results else []
    for row, p_holm in zip(results, adjusted):
        row["p_holm"] = float(p_holm)
        row["significant_holm_alpha_0_05"] = int(p_holm < 0.05)
    write_csv(output_name, results, list(results[0]) if results else [])
    return results


def game_diagnostics(history, output_name="game_diagnostics.csv"):
    """Agrège récompenses brutes, améliorations et fréquences observées."""
    groups = defaultdict(list)
    for row in history:
        if row["algorithm"] not in ("game", "game_legacy"):
            continue
        if int(row["generation"]) == 0:
            continue
        groups[(row["problem"], row["algorithm"])].append(row)
    diagnostics = []
    for (problem, algorithm), rows in sorted(groups.items()):
        diagnostics.append({
            "problem": problem, "algorithm": algorithm,
            "n_runs": len({int(row["seed"]) for row in rows}),
            "r0_raw_mean": float(np.mean([float(row["r0_raw"]) for row in rows])),
            "r1_raw_mean": float(np.mean([float(row["r1_raw"]) for row in rows])),
            "improved_frac_mean": float(np.mean(
                [float(row["improved_frac"]) for row in rows])),
            "p0_min": min(float(row["p0"]) for row in rows),
            "p0_max": max(float(row["p0"]) for row in rows),
        })
    write_csv(output_name, diagnostics,
              list(diagnostics[0]) if diagnostics else [])
    return diagnostics


def summarize_mu_population(rows, output_name="mu_population_summary.csv"):
    """Résumé descriptif des variations de plancher et population."""
    groups = defaultdict(list)
    for row in rows:
        groups[(row["problem"], float(row["probability_floor"]),
                int(row["population_size"]))].append(row)
    summary = []
    for (problem, mu, population), items in sorted(groups.items()):
        values = np.asarray([float(row["best"]) for row in items])
        summary.append({
            "problem": problem, "probability_floor": mu,
            "population_size": population, "n": len(items),
            "best_mean": float(np.mean(values)),
            "best_median": float(np.median(values)),
            "best_std": float(np.std(values, ddof=1)) if len(values) > 1 else 0.0,
            "successes": sum(int(row["success"]) for row in items),
            "seconds_mean": float(np.mean([float(row["seconds"]) for row in items])),
        })
    write_csv(output_name, summary, list(summary[0]) if summary else [])
    return summary


def convergence_figures(history, prefix="convergence"):
    by_group = defaultdict(list)
    for row in history:
        by_group[(row["problem"], row["algorithm"])].append(row)
    problems = sorted(set(row["problem"] for row in history))
    for problem in problems:
        fig, ax = plt.subplots(figsize=(7.2, 4.5))
        for algorithm, color in (("fixed", "#5975a4"),
                                 ("roulette", "#cc8963"),
                                 ("game", "#55a868")):
            runs = by_group.get((problem, algorithm), [])
            if not runs:
                continue
            trajectories = defaultdict(dict)
            for row in runs:
                trajectories[int(row["seed"])][int(row["evaluations"])] = float(row["best"])
            eval_grid = sorted(set.intersection(*(set(v) for v in trajectories.values())))
            if not eval_grid:
                continue
            matrix = np.asarray([[trajectories[s][x] for x in eval_grid]
                                 for s in sorted(trajectories)])
            mean = matrix.mean(axis=0)
            std = matrix.std(axis=0, ddof=1) if matrix.shape[0] > 1 else np.zeros_like(mean)
            ax.plot(eval_grid, mean, label=algorithm, color=color)
            ax.fill_between(eval_grid, np.maximum(0, mean - std), mean + std,
                            color=color, alpha=0.18)
        ax.set(title="Convergence moyenne — " + problem,
               xlabel="Évaluations de la fonction objectif", ylabel="Meilleure valeur")
        ax.grid(alpha=0.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(RESULTS / (prefix + "_" + problem + ".png"), dpi=160)
        plt.close(fig)


def strategy_figure(history, output_name="strategies.png"):
    problems = sorted(set(row["problem"] for row in history))
    fig, axes = plt.subplots(1, len(problems), figsize=(6.0 * len(problems), 4.4),
                             squeeze=False)
    for ax, problem in zip(axes[0], problems):
        runs = [r for r in history if r["problem"] == problem
                and r["algorithm"] == "game"]
        by_seed = defaultdict(list)
        for row in runs:
            by_seed[int(row["seed"])].append(row)
        if not by_seed:
            continue
        grid = sorted(set.intersection(*[
            {int(row["evaluations"]) for row in run} for run in by_seed.values()]))
        if not grid:
            continue
        p0 = np.asarray([[next(float(r["p0"]) for r in run
                               if int(r["evaluations"]) == point) for point in grid]
                         for run in by_seed.values()])
        ax.plot(grid, p0.mean(axis=0), label="mutation locale")
        ax.plot(grid, 1.0 - p0.mean(axis=0), label="mutation exploratoire")
        if p0.shape[0] > 1:
            std = p0.std(axis=0, ddof=1)
            ax.fill_between(grid, np.maximum(0, p0.mean(axis=0) - std),
                            np.minimum(1, p0.mean(axis=0) + std), alpha=0.2)
        ax.set(title=problem, xlabel="Évaluations", ylabel="Probabilité moyenne")
        ax.set_ylim(0, 1)
        ax.grid(alpha=0.25)
        ax.legend()
    fig.suptitle("Évolution des stratégies du jeu")
    fig.tight_layout()
    fig.savefig(RESULTS / output_name, dpi=160)
    plt.close(fig)


def reward_figure(history, output_name="rewards.png"):
    """Trace l'évolution moyenne des récompenses brutes de chaque opérateur."""
    problems = sorted(set(row["problem"] for row in history
                          if row["algorithm"] == "game"))
    if not problems:
        return
    fig, axes = plt.subplots(1, len(problems), figsize=(6.0 * len(problems), 4.3),
                             squeeze=False)
    for ax, problem in zip(axes[0], problems):
        by_seed = defaultdict(list)
        for row in history:
            if row["problem"] == problem and row["algorithm"] == "game":
                by_seed[int(row["seed"])].append(row)
        grid = sorted(set.intersection(*[
            {int(row["evaluations"]) for row in run} for run in by_seed.values()]))
        if not grid:
            continue
        for key, label in (("r0_raw", "mutation locale"),
                           ("r1_raw", "mutation exploratoire")):
            values = np.asarray([[next(float(row[key]) for row in run
                                       if int(row["evaluations"]) == point)
                                 for point in grid] for run in by_seed.values()])
            ax.plot(grid, values.mean(axis=0), label=label)
        ax.set(title=problem, xlabel="Évaluations", ylabel="Récompense brute moyenne")
        ax.grid(alpha=0.25)
        ax.legend()
    fig.suptitle("Récompenses observées par opérateur")
    fig.tight_layout()
    fig.savefig(RESULTS / output_name, dpi=160)
    plt.close(fig)


def boxplot_figure(rows, output_name="boxplots.png"):
    problems = sorted(set(row["problem"] for row in rows))
    fig, axes = plt.subplots(1, len(problems),
                             figsize=(5.4 * len(problems), 4.5), squeeze=False)
    for ax, problem in zip(axes[0], problems):
        data, labels = [], []
        for algorithm in ("fixed", "roulette", "game"):
            values = [float(row["best"]) for row in rows
                      if row["problem"] == problem and row["algorithm"] == algorithm]
            if values:
                data.append(values)
                labels.append(algorithm)
        version = tuple(int(part) for part in matplotlib.__version__.split(".")[:2])
        label_argument = {"tick_labels": labels} if version >= (3, 9) else {"labels": labels}
        ax.boxplot(data, showfliers=False, **label_argument)
        ax.set_title(problem)
        ax.set_ylabel("Meilleure valeur finale")
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("Valeurs finales par méthode")
    fig.tight_layout()
    fig.savefig(RESULTS / output_name, dpi=160)
    plt.close(fig)


def sensitivity_figure(rows):
    problems = sorted(set(row["problem"] for row in rows))
    fig, axes = plt.subplots(1, len(problems),
                             figsize=(6.2 * len(problems), 4.5), squeeze=False)
    for ax, problem in zip(axes[0], problems):
        subset = [row for row in rows if row["problem"] == problem]
        rhos = sorted(set(float(row["congestion"]) for row in subset))
        etas = sorted(set(float(row["learning_rate"]) for row in subset))
        for rho in rhos:
            means = []
            for eta in etas:
                values = [float(row["best"]) for row in subset
                          if float(row["congestion"]) == rho
                          and float(row["learning_rate"]) == eta]
                means.append(float(np.mean(values)))
            ax.plot(etas, means, marker="o", label="rho=%.2f" % rho)
        ax.set_xticks(etas)
        ax.set(title=problem, xlabel="Taux d'apprentissage eta",
               ylabel="Meilleure valeur moyenne")
        ax.set_xscale("log")
        ax.set_xticks(etas, labels=["%.2g" % eta for eta in etas])
        ax.grid(alpha=0.25)
        ax.legend(title="Congestion")
    fig.suptitle("Sensibilité aux paramètres du jeu")
    fig.tight_layout()
    fig.savefig(RESULTS / "sensitivity.png", dpi=160)
    plt.close(fig)


def sensitivity_strategy_figure(rows):
    """Trace la fréquence locale pour les différents eta à rho=0,25."""
    problems = sorted(set(row["problem"] for row in rows))
    fig, axes = plt.subplots(1, len(problems),
                             figsize=(6.2 * len(problems), 4.5), squeeze=False)
    for ax, problem in zip(axes[0], problems):
        selected = [row for row in rows if row["problem"] == problem
                    and float(row["congestion"]) == 0.25]
        etas = sorted(set(float(row["learning_rate"]) for row in selected))
        for eta in etas:
            runs = defaultdict(list)
            for row in selected:
                if float(row["learning_rate"]) == eta:
                    runs[int(row["seed"])].append(row)
            if not runs:
                continue
            grid = sorted(set.intersection(*[
                {int(row["evaluations"]) for row in run} for run in runs.values()]))
            values = np.asarray([[next(float(r["p0"]) for r in run
                                       if int(r["evaluations"]) == point)
                                 for point in grid] for run in runs.values()])
            mean = values.mean(axis=0)
            std = values.std(axis=0, ddof=1) if values.shape[0] > 1 else np.zeros_like(mean)
            ax.plot(grid, mean, label="eta=%.2g" % eta)
            ax.fill_between(grid, np.maximum(0.0, mean - std),
                            np.minimum(1.0, mean + std), alpha=0.12)
        ax.set(title=problem + " (rho=0,25)", xlabel="Évaluations",
               ylabel="Probabilité moyenne de mutation locale")
        ax.set_ylim(0.0, 1.0)
        ax.grid(alpha=0.25)
        ax.legend(title="Taux d'apprentissage")
    fig.suptitle("La sensibilité du jeu fait évoluer ses fréquences")
    fig.tight_layout()
    fig.savefig(RESULTS / "sensitivity_strategies.png", dpi=160)
    plt.close(fig)



def sensitivity_factor_tests(rows, output_name="sensitivity_factor_tests.csv"):
    """Friedman par blocs de graines : eta/rho, puis mu et population."""
    results = []
    # Sensibilité eta/rho : moyenne sur l'autre facteur pour chaque seed.
    for problem in sorted({r["problem"] for r in rows}):
        subset = [r for r in rows if r["problem"] == problem]
        for factor, nuisance in (("learning_rate", "congestion"),
                                 ("congestion", "learning_rate")):
            levels = sorted({float(r[factor]) for r in subset})
            seeds = sorted({int(r["seed"]) for r in subset})
            samples = []
            for level in levels:
                vals = []
                for seed in seeds:
                    cell = [float(r["best"]) for r in subset
                            if int(r["seed"]) == seed and float(r[factor]) == level]
                    if cell:
                        vals.append(float(np.mean(cell)))
                samples.append(vals)
            valid = min((len(x) for x in samples), default=0)
            if len(levels) >= 3 and valid >= 2:
                stat, pval = friedmanchisquare(*[x[:valid] for x in samples])
            else:
                stat, pval = float("nan"), float("nan")
            results.append({"problem": problem, "factor": factor,
                            "levels": ";".join(map(str, levels)), "n_blocks": valid,
                            "test": "Friedman", "statistic": float(stat), "p_value": float(pval)})
    # mu et population : bloc = seed, moyenné sur l'autre facteur.
    mu_path = RESULTS / "mu_population_runs.csv"
    if mu_path.exists():
        mu_rows = read_csv("mu_population_runs.csv")
        for problem in sorted({r["problem"] for r in mu_rows}):
            subset = [r for r in mu_rows if r["problem"] == problem]
            for factor, other in (("probability_floor", "population_size"),
                                  ("population_size", "probability_floor")):
                levels = sorted({float(r[factor]) for r in subset})
                seeds = sorted({int(r["seed"]) for r in subset})
                samples=[]
                for level in levels:
                    vals=[]
                    for seed in seeds:
                        cell=[float(r["best"]) for r in subset if int(r["seed"])==seed
                              and float(r[factor])==level]
                        if cell: vals.append(float(np.mean(cell)))
                    samples.append(vals)
                valid=min((len(x) for x in samples), default=0)
                if len(levels)>=3 and valid>=2:
                    stat,pval=friedmanchisquare(*[x[:valid] for x in samples])
                else: stat,pval=float("nan"),float("nan")
                results.append({"problem":problem,"factor":factor,
                                "levels":";".join(map(str,levels)),"n_blocks":valid,
                                "test":"Friedman","statistic":float(stat),"p_value":float(pval)})
    # Correction Holm sur la famille de tests de facteurs.
    valid_idx=[i for i,r in enumerate(results) if np.isfinite(r["p_value"])]
    adj=holm_adjust([results[i]["p_value"] for i in valid_idx])
    for r in results: r["p_holm"] = float("nan")
    for i,v in zip(valid_idx,adj): results[i]["p_holm"]=float(v)
    write_csv(output_name, results, list(results[0]) if results else [])
    return results


def berlin52_cost_metrics(rows, output_name="berlin52_cost_metrics.csv"):
    """Écart à l'optimum TSPLIB (7542) et coût relatif vs fixed."""
    subset=[r for r in rows if r["problem"]=="berlin52"]
    groups=defaultdict(list)
    for r in subset: groups[r["algorithm"]].append(r)
    base=float(np.mean([float(r["seconds"]) for r in groups.get("fixed",[])]))
    out=[]
    for alg,items in sorted(groups.items()):
        vals=np.asarray([float(r["best"]) for r in items])
        sec=float(np.mean([float(r["seconds"]) for r in items]))
        out.append({"algorithm":alg,"n":len(items),"known_optimum":7542,
                    "best_mean":float(np.mean(vals)),"best_median":float(np.median(vals)),
                    "gap_mean_percent":float(np.mean((vals-7542)/7542*100)),
                    "gap_best_percent":float((np.min(vals)-7542)/7542*100),
                    "seconds_mean":sec,"time_overhead_vs_fixed_percent":
                    float((sec/base-1)*100) if base>0 else float("nan")})
    write_csv(output_name,out,list(out[0]) if out else [])
    return out


def analyze_extra_campaigns():
    for filename, summary_name in (("single_operator_runs.csv","single_operator_summary.csv"),
                                   ("population10_runs.csv","population10_summary.csv")):
        path=RESULTS/filename
        if path.exists():
            rows=read_csv(filename)
            summarize_runs(rows,summary_name)
            # Include all five methods in the common paired-test machinery.
            paired=[]
            for r in rows:
                if r["algorithm"] in ("fixed","roulette","game"):
                    paired.append(r)
            if filename.startswith("population10"):
                paired_tests(paired,"population10_wilcoxon.csv")
    if (RESULTS/"single_operator_runs.csv").exists():
        solo=read_csv("single_operator_runs.csv")
        main=read_csv("runs.csv")
        single_operator_tests(main,solo)
    if (RESULTS/"runs.csv").exists():
        berlin52_cost_metrics(read_csv("runs.csv"))
    if (RESULTS/"high_budget_runs.csv").exists():
        berlin52_cost_metrics(read_csv("high_budget_runs.csv"),
                              "berlin52_cost_metrics_24000.csv")
    if (RESULTS/"population10_history.csv").exists():
        pop_history=read_csv("population10_history.csv")
        convergence_figures(pop_history,prefix="population10_convergence")
        strategy_figure(pop_history,"population10_strategies.png")
    if (RESULTS/"second_tsp_runs.csv").exists():
        second=read_csv("second_tsp_runs.csv")
        summarize_runs(second,"second_tsp_summary.csv")
        paired_tests(second,"second_tsp_wilcoxon.csv")
        hpath=RESULTS/"second_tsp_history.csv"
        if hpath.exists():
            h=read_csv("second_tsp_history.csv")
            convergence_figures(h,prefix="second_tsp_convergence")
            strategy_figure(h,"second_tsp_strategies.png")
    if (RESULTS/"sensitivity_runs.csv").exists():
        sensitivity_factor_tests(read_csv("sensitivity_runs.csv"))



def single_operator_tests(main_rows, solo_rows, output_name="single_operator_wilcoxon.csv"):
    """Wilcoxon apparié et A12 du jeu contre chaque référence mono-opérateur."""
    lookup={(r["problem"],r["algorithm"],int(r["seed"])):float(r["best"])
            for r in main_rows+solo_rows}
    out=[]
    for problem in sorted({r["problem"] for r in solo_rows}):
        for ref in ("local_only","exploratory_only"):
            seeds=sorted(seed for p,a,seed in lookup if p==problem and a=="game"
                         and (problem,ref,seed) in lookup)
            game=np.asarray([lookup[(problem,"game",seed)] for seed in seeds])
            base=np.asarray([lookup[(problem,ref,seed)] for seed in seeds])
            diff=game-base
            if len(seeds) and not np.allclose(diff,0):
                test=wilcoxon(game,base,zero_method="pratt",method="auto")
                stat,pv=float(test.statistic),float(test.pvalue)
            else: stat,pv=0.0,1.0
            a12=float(np.mean((game<base).astype(float)+0.5*(game==base))) if len(seeds) else float("nan")
            out.append({"problem":problem,"comparison":"game_vs_"+ref,
                        "n_pairs":len(seeds),"wilcoxon_statistic":stat,"p_raw":pv,
                        "A12_game_better_lower_is_better":a12,
                        "median_paired_difference_game_minus_reference":float(np.median(diff)) if len(diff) else float("nan")})
    idx=[i for i,r in enumerate(out) if np.isfinite(r["p_raw"])]
    adj=holm_adjust([out[i]["p_raw"] for i in idx])
    for r in out:r["p_holm"]=float("nan")
    for i,v in zip(idx,adj):out[i]["p_holm"]=float(v)
    write_csv(output_name,out,list(out[0]) if out else [])
    return out


def main():
    main_rows = read_csv("runs.csv")
    history_path = RESULTS / "history.csv"
    history = read_csv("history.csv") if history_path.exists() else []
    summarize_runs(main_rows, "summary.csv")
    paired_tests(main_rows)
    boxplot_figure(main_rows)
    if history:
        convergence_figures(history)
        strategy_figure(history)
        reward_figure(history)
    if (RESULTS / "sensitivity_runs.csv").exists():
        sens_rows = read_csv("sensitivity_runs.csv")
        summarize_runs(sens_rows, "sensitivity_summary.csv")
        sensitivity_figure(sens_rows)
        if (len(set(float(row["learning_rate"]) for row in sens_rows)) > 3
                and (RESULTS / "sensitivity_history.csv").exists()):
            sensitivity_strategy_figure(read_csv("sensitivity_history.csv"))
    if (RESULTS / "high_budget_runs.csv").exists():
        high_rows = read_csv("high_budget_runs.csv")
        summarize_runs(high_rows, "high_budget_summary.csv")
        paired_tests(high_rows, "high_budget_wilcoxon.csv")
        boxplot_figure(high_rows, output_name="boxplots_24000.png")
        high_history_path = RESULTS / "high_budget_history.csv"
        if high_history_path.exists():
            high_history = read_csv("high_budget_history.csv")
            convergence_figures(high_history, prefix="convergence_24000")
            strategy_figure(high_history, output_name="strategies_24000.png")
            reward_figure(high_history, output_name="rewards_24000.png")
            game_diagnostics(high_history, "game_diagnostics_24000.csv")
    ablation_file = RESULTS / "ablation_runs.csv"
    if ablation_file.exists():
        ablation_rows = read_csv("ablation_runs.csv")
        summarize_runs(ablation_rows, "ablation_summary.csv")
        paired_ablation_tests(ablation_rows)
        ablation_history_path = RESULTS / "ablation_history.csv"
        if ablation_history_path.exists():
            ablation_history = read_csv("ablation_history.csv")
            # The normalized game duplicates main runs by seed; include only
            # the legacy trace to keep each updated-game run counted once.
            legacy_history = [row for row in ablation_history
                              if row["algorithm"] == "game_legacy"]
            game_diagnostics(history + legacy_history)
    mu_population_file = RESULTS / "mu_population_runs.csv"
    if mu_population_file.exists():
        summarize_mu_population(read_csv("mu_population_runs.csv"))
    analyze_extra_campaigns()
    if RESULTS.resolve() == (ROOT / "results").resolve():
        from experiments.report_tables import update_report
        update_report()
    print("Analyse écrite sous %s." % RESULTS)


if __name__ == "__main__":
    main()
