"""Rend les tableaux numériques du rapport depuis les CSV sauvegardés."""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
REPORT = ROOT / "docs" / "rapport.md"

PROBLEM_ORDER = ("rastrigin", "rosenbrock", "tsp20", "berlin52")
PROBLEM_LABELS = {
    "rastrigin": "Rastrigin-10D",
    "rosenbrock": "Rosenbrock-10D",
    "tsp20": "TSP-20",
    "berlin52": "Berlin52",
}
ALGORITHM_ORDER = ("fixed", "roulette", "game", "game_legacy")
CORE_ALGORITHM_ORDER = ("fixed", "roulette", "game")
ALGORITHM_LABELS = {
    "fixed": "Fixe", "roulette": "Roulette", "game": "Jeu corrigé",
    "game_legacy": "Jeu legacy",
}


def read_rows(path: Path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def _table_block(headers, rows):
    result = ["| " + " | ".join(headers) + " |",
              "| " + " | ".join("---:" if i else "---" for i in range(len(headers))) + " |"]
    result.extend("| " + " | ".join(str(cell) for cell in row) + " |"
                  for row in rows)
    return "\n".join(result)


def _replace_section(document: str, name: str, content: str) -> str:
    start = "<!-- " + name + "_START -->"
    end = "<!-- " + name + "_END -->"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
    replacement = start + "\n" + content + "\n" + end
    updated, count = pattern.subn(lambda _match: replacement, document)
    if count != 1:
        raise ValueError("Marqueurs de rapport manquants ou ambigus: " + name)
    return updated


def render_main_table(summary_rows):
    by_key = {(row["problem"], row["algorithm"]): row for row in summary_rows}
    rows = []
    for problem in PROBLEM_ORDER:
        for algorithm in CORE_ALGORITHM_ORDER:
            item = by_key[(problem, algorithm)]
            count = int(item["n_successful"])
            if count:
                speed = "%.1f (%d)" % (
                    float(item["evals_to_target_mean_successful"]), count)
            else:
                speed = "— (0)"
            rows.append([
                PROBLEM_LABELS[problem], ALGORITHM_LABELS[algorithm],
                "%.4f" % float(item["best_value_min"]),
                "%.4f ± %.4f" % (float(item["best_value_mean"]),
                                  float(item["best_value_std"])),
                "%.4f" % float(item["best_value_median"]),
                "%d/%d (%.1f%%)" % (
                    int(item["successes"]), int(item["n"]),
                    100.0 * float(item["success_rate"])),
                ("%s/%d" % (item["strict_successes_posthoc_f_le_10"], int(item["n"]))
                 if problem == "rosenbrock" else "—"),
                speed, "%.4f" % float(item["seconds_mean"]),
            ])
    return _table_block([
        "Instance", "Méthode", "Meilleure valeur", "Moyenne ± écart-type",
        "Médiane", "Succès au seuil du problème",
        "Succès strict a posteriori (Rosenbrock f≤10)",
        "Évaluations au seuil (n)", "Temps moyen (s)",
    ], rows)


def render_wilcoxon_table(test_rows):
    ordered = []
    for problem in PROBLEM_ORDER:
        for baseline in ("fixed", "roulette"):
            key = "game_vs_" + baseline
            row = next(item for item in test_rows
                       if item["problem"] == problem and item["comparison"] == key)
            ordered.append([
                PROBLEM_LABELS[problem],
                "Jeu – " + ALGORITHM_LABELS[baseline],
                "%.4f" % float(row["median_paired_difference_game_minus_reference"]),
                "%.4f" % float(row["p_raw"]),
                "%.4f" % float(row["p_holm"]),
                "Oui" if int(row["significant_holm_alpha_0_05"]) else "Non",
            ])
    return _table_block([
        "Instance", "Comparaison", "Différence médiane", "p brute",
        "p corrigée Holm", "Significatif à 0,05",
    ], ordered)


def render_sensitivity_table(rows, problem):
    selected = [row for row in rows if row["problem"] == problem]
    groups = defaultdict(list)
    for row in selected:
        groups[(float(row["learning_rate"]), float(row["congestion"]))].append(row)
    etas = sorted({key[0] for key in groups})
    rhos = sorted({key[1] for key in groups})
    table_rows = []
    for eta in etas:
        cells = ["%.2f" % eta]
        for rho in rhos:
            values = groups[(eta, rho)]
            scores = [float(row["best"]) for row in values]
            mean = sum(scores) / len(scores)
            variance = sum((score - mean) ** 2 for score in scores) / (len(scores) - 1)
            successes = sum(int(row["success"]) for row in values)
            cells.append("%.4f ± %.4f (%d/%d)" % (
                mean, variance ** 0.5, successes, len(values)))
        table_rows.append(cells)
    return _table_block(["eta / rho"] + ["%.2f" % rho for rho in rhos], table_rows)


def render_high_budget_table(summary_rows):
    by_key = {(row["problem"], row["algorithm"]): row for row in summary_rows}
    rows = []
    for problem in PROBLEM_ORDER:
        for algorithm in CORE_ALGORITHM_ORDER:
            item = by_key[(problem, algorithm)]
            count = int(item["n_successful"])
            speed = ("%.1f (%d)" % (
                float(item["evals_to_target_mean_successful"]), count)
                     if count else "— (0)")
            if problem == "berlin52":
                gap = "%.2f%%" % (
                    100.0 * (float(item["best_value_mean"]) / 7542.0 - 1.0))
            else:
                gap = "—"
            rows.append([
                PROBLEM_LABELS[problem], ALGORITHM_LABELS[algorithm],
                "%.4f" % float(item["best_value_min"]),
                "%.4f ± %.4f" % (float(item["best_value_mean"]),
                                  float(item["best_value_std"])),
                "%.4f" % float(item["best_value_median"]),
                "%d/%d (%.1f%%)" % (
                    int(item["successes"]), int(item["n"]),
                    100.0 * float(item["success_rate"])),
                speed, "%.4f" % float(item["seconds_mean"]), gap,
            ])
    return _table_block([
        "Instance", "Méthode", "Meilleure valeur", "Moyenne ± écart-type",
        "Médiane", "Succès", "Évaluations au seuil (n)", "Temps moyen (s)",
        "Écart moyen à l'optimum",
    ], rows)


def render_four_method_table(main_summary, ablation_summary):
    # La campagne principale fait foi pour fixe, roulette et game : l'ablation
    # réexécute game avec les mêmes fitness, mais avec un autre chronométrage.
    by_key = {(row["problem"], row["algorithm"]): row for row in ablation_summary}
    by_key.update({(row["problem"], row["algorithm"]): row for row in main_summary})
    rows = []
    for problem in PROBLEM_ORDER:
        for algorithm in ("fixed", "roulette", "game_legacy", "game"):
            item = by_key[(problem, algorithm)]
            rows.append([
                PROBLEM_LABELS[problem], ALGORITHM_LABELS[algorithm],
                "%.4f ± %.4f" % (float(item["best_value_mean"]),
                                  float(item["best_value_std"])),
                "%.4f" % float(item["best_value_median"]),
                "%.4f" % float(item["seconds_mean"]),
            ])
    return _table_block([
        "Instance", "Méthode", "Moyenne ± écart-type", "Médiane",
        "Temps moyen (s)",
    ], rows)


def render_ablation_wilcoxon(test_rows):
    rows = []
    for problem in PROBLEM_ORDER:
        item = next(row for row in test_rows if row["problem"] == problem)
        rows.append([
            PROBLEM_LABELS[problem],
            "%.4f" % float(item["median_paired_difference_game_minus_legacy"]),
            "%.4f" % float(item["p_raw"]),
            "%.4f" % float(item["p_holm"]),
            "Oui" if int(item["significant_holm_alpha_0_05"]) else "Non",
        ])
    return _table_block([
        "Instance", "Différence médiane (corrigé − legacy)", "p brute",
        "p corrigée Holm (famille ablation)", "Significatif à 0,05",
    ], rows)


def render_diagnostic_table(rows):
    selected = [row for row in rows if row["algorithm"] == "game"]
    table = []
    for problem in PROBLEM_ORDER:
        item = next(row for row in selected if row["problem"] == problem)
        table.append([
            PROBLEM_LABELS[problem], "%.6f" % float(item["r0_raw_mean"]),
            "%.6f" % float(item["r1_raw_mean"]),
            "%.3f" % float(item["improved_frac_mean"]),
            "%.4f" % float(item["p0_min"]),
            "%.4f" % float(item["p0_max"]),
        ])
    return _table_block([
        "Instance", "Récompense brute locale", "Récompense brute exploratoire",
        "Enfants améliorants (fraction)", "p0 min", "p0 max",
    ], table)


def render_mu_population_table(rows):
    table = []
    for row in sorted(rows, key=lambda item: (
            item["problem"], float(item["probability_floor"]),
            int(item["population_size"]))):
        table.append([
            PROBLEM_LABELS[row["problem"]],
            "%.2f" % float(row["probability_floor"]),
            str(int(row["population_size"])), str(int(row["n"])),
            "%.4f ± %.4f" % (float(row["best_mean"]), float(row["best_std"])),
            "%.4f" % float(row["best_median"]),
        ])
    return _table_block([
        "Instance", "Plancher mu", "Population", "Runs",
        "Moyenne ± écart-type", "Médiane",
    ], table)


def render_campaign_facts():
    campaigns = (
        ("runs.csv", "campagne principale"),
        ("sensitivity_runs.csv", "sensibilité eta-rho"),
        ("high_budget_runs.csv", "budget étendu"),
        ("ablation_runs.csv", "ablation"),
        ("mu_population_runs.csv", "sensibilité mu-population"),
    )
    chunks = []
    total_runs = 0
    total_evaluations = 0
    for filename, label in campaigns:
        path = RESULTS / filename
        if not path.exists():
            continue
        rows = read_rows(path)
        total_runs += len(rows)
        total_evaluations += sum(int(row["evaluations"]) for row in rows)
        chunks.append("%s : %s runs" % (
            label, format(len(rows), ",").replace(",", " ")))
    runs_label = format(total_runs, ",").replace(",", " ")
    evaluations_label = format(total_evaluations, ",").replace(",", " ")
    return ("Les CSV recensent " + ", ".join(chunks) + "; soit "
            + runs_label + " runs et " + evaluations_label
            + " évaluations objectif au total.")


def fmt(value, digits=4):
    """Format numérique français pour les phrases alimentées par les CSV."""
    return ("%.*f" % (digits, float(value))).replace(".", ",")


def render_discussion(main_rows, main_summary, main_tests, high_summary,
                      high_tests, ablation_summary, ablation_tests,
                      diagnostics, sensitivity_rows, mu_population_summary):
    summary = {(row["problem"], row["algorithm"]): row for row in main_summary}
    high = {(row["problem"], row["algorithm"]): row for row in high_summary}
    legacy = {(row["problem"], row["algorithm"]): row
              for row in ablation_summary}
    names = ("rastrigin", "rosenbrock", "tsp20", "berlin52")
    roulette_wins = sum(
        float(summary[(p, "roulette")]["best_value_mean"])
        < float(summary[(p, "game")]["best_value_mean"]) for p in names)
    game_sig = sum(int(row["significant_holm_alpha_0_05"]) for row in main_tests)
    ablation_sig = sum(int(row["significant_holm_alpha_0_05"])
                       for row in ablation_tests)
    ablation_wins = sum(
        float(legacy[(p, "game")]["best_value_mean"])
        < float(legacy[(p, "game_legacy")]["best_value_mean"])
                        for p in names)
    if game_sig == 0:
        main_significance = "aucune différence ne reste significative"
    else:
        main_significance = "%d différence(s) reste(nt) significative(s)" % game_sig
    def cas(count):
        return "les quatre cas" if count == 4 else "%d cas sur quatre" % count

    lines = [
        "Au budget principal, la roulette a une moyenne finale plus basse que le "
        "jeu corrigé dans %s. Parmi les huit comparaisons "
        "appariées jeu-référence, %s après correction de Holm. Le tableau à "
        "quatre méthodes compare aussi le nouveau jeu à son ancienne version."
        % (cas(roulette_wins), main_significance),
        "Dans l'ablation appariée, la normalisation par génération donne une "
        "moyenne finale plus basse que l'échelle legacy dans %s. Après Holm, "
        "la famille d'ablation retient %s."
        % (cas(ablation_wins),
           "aucune comparaison significative sur quatre" if ablation_sig == 0
           else "une comparaison significative sur quatre" if ablation_sig == 1
           else "%d comparaisons significatives sur quatre" % ablation_sig),
    ]
    if "rosenbrock" in names:
        lines.append(
            "Pour Rosenbrock, le seuil de succès opérationnel f≤50 n'est pas "
            "discriminant au vu des meilleures valeurs finales. La moyenne et "
            "la médiane sont les mesures principales; la colonne de succès "
            "strict f≤10 est uniquement descriptive et a été calculée après "
            "coup à partir des résultats finaux.")
        rosen_tests = next(row for row in main_tests
                           if row["problem"] == "rosenbrock"
                           and row["comparison"] == "game_vs_fixed")
        fixed_values = [float(row["best"]) for row in main_rows
                        if row["problem"] == "rosenbrock"
                        and row["algorithm"] == "fixed"]
        game_values = [float(row["best"]) for row in main_rows
                       if row["problem"] == "rosenbrock"
                       and row["algorithm"] == "game"]
        fixed_row = summary[("rosenbrock", "fixed")]
        game_row = summary[("rosenbrock", "game")]
        if float(game_row["best_value_std"]) < float(fixed_row["best_value_std"]):
            lines.append(
                "Sur Rosenbrock à budget principal, l'écart-type du jeu corrigé "
                "est %s, contre %s pour le GA fixe; leurs médianes sont %s et "
                "%s, et leurs maxima observés sont %s et %s. L'écart de "
                "dispersion persiste, mais le contraste jeu-fixe n'est pas "
                "significatif après Holm (p corrigée %s)." % (
                    fmt(game_row["best_value_std"]),
                    fmt(fixed_row["best_value_std"]),
                    fmt(game_row["best_value_median"]),
                    fmt(fixed_row["best_value_median"]),
                    fmt(max(game_values)), fmt(max(fixed_values)),
                    fmt(rosen_tests["p_holm"])))
    if high:
        tsp_fixed = high[("tsp20", "fixed")]
        tsp_game = high[("tsp20", "game")]
        tsp_roulette = high[("tsp20", "roulette")]
        berlin = [high[("berlin52", alg)] for alg in ("fixed", "roulette", "game")]
        gap = [100.0 * (float(item["best_value_mean"]) / 7542.0 - 1.0)
               for item in berlin]
        rastrigin_success = [high[("rastrigin", alg)]["successes"]
                             for alg in ("fixed", "roulette", "game")]
        high_sig = sum(int(row["significant_holm_alpha_0_05"])
                       for row in high_tests)
        lines.append(
            "À 24 000 évaluations, les trois méthodes atteignent le seuil de "
            "Rastrigin dans %s runs chacune. Sur TSP-20, les écarts-types sont "
            "%s (fixe), %s (roulette) et %s (jeu); %s différence ne reste "
            "significative après correction dans cette campagne. Pour Berlin52, "
            "les moyennes restent entre %s et %s, soit %s–%s %% au-dessus de "
            "l'optimum TSPLIB de 7542." % (
                ", ".join(str(int(value)) for value in rastrigin_success),
                fmt(tsp_fixed["best_value_std"]), fmt(tsp_roulette["best_value_std"]),
                fmt(tsp_game["best_value_std"]),
                "aucune" if high_sig == 0 else str(high_sig),
                fmt(min(item["best_value_mean"] for item in berlin)),
                fmt(max(item["best_value_mean"] for item in berlin)),
                fmt(min(gap), 2), fmt(max(gap), 2)))
    diag = {row["problem"]: row for row in diagnostics
            if row["algorithm"] == "game"}
    if diag:
        ranges = []
        for problem in names:
            item = diag[problem]
            ranges.append("%s : p0 de %s à %s" % (
                PROBLEM_LABELS[problem], fmt(item["p0_min"]), fmt(item["p0_max"])))
        lines.append(
            "Le diagnostic par génération montre la fréquence locale p0 dans "
            "les plages suivantes : " + "; ".join(ranges) + ". Les moyennes "
            "des récompenses brutes et la fraction d'enfants améliorants sont "
            "détaillées dans le tableau et les traces dédiées.")
    # À rho=0, la matrice n'a plus de pénalité de partage : l'actualisation est
    # une mise à jour multiplicative des récompenses empiriques.
    rho_means = {}
    for problem in ("rastrigin", "tsp20"):
        for rho in (0.0, 0.25, 0.5):
            values = [float(row["best"]) for row in sensitivity_rows
                      if row["problem"] == problem
                      and float(row["congestion"]) == rho]
            if values:
                rho_means[(problem, rho)] = sum(values) / len(values)
    if rho_means:
        best_rhos = {}
        for problem in ("rastrigin", "tsp20"):
            choices = [(rho_means[(problem, rho)], rho) for rho in (0.0, 0.25, 0.5)
                       if (problem, rho) in rho_means]
            if choices:
                best_rhos[problem] = min(choices)[1]
        if len(set(best_rhos.values())) > 1:
            congestion_sentence = (
                "En moyennant tous les taux d'apprentissage, le rho de plus basse "
                "moyenne est %s sur Rastrigin et %s sur TSP-20. La meilleure "
                "cellule de chaque tableau peut correspondre à un autre rho; la "
                "grille ne montre donc pas un bénéfice uniforme du terme de "
                "congestion."
                % (fmt(best_rhos["rastrigin"], 2), fmt(best_rhos["tsp20"], 2)))
        else:
            congestion_sentence = (
                "La valeur de rho donnant la moyenne la plus basse sur la grille "
                "est %s pour les deux instances; ce classement descriptif ne "
                "suffit pas à établir un avantage général du terme de congestion."
                % fmt(next(iter(best_rhos.values())), 2))
        lines.append(
            "À rho=0, le coût de congestion disparaît et la dynamique devient "
            "une mise à jour multiplicative de type exponential weights sur les "
            "récompenses. " + congestion_sentence)
    mu_lines = []
    if mu_population_summary:
        for problem in ("rastrigin", "tsp20"):
            candidates = [row for row in mu_population_summary
                          if row["problem"] == problem]
            if candidates:
                best = min(candidates,
                           key=lambda item: float(item["best_mean"]))
                mu_lines.append("%s : meilleure moyenne descriptive pour mu=%s, "
                                "population %s" % (
                    PROBLEM_LABELS[problem], fmt(best["probability_floor"], 2),
                    int(best["population_size"])))
    if mu_lines:
        lines.append(
            "L'étude complémentaire fait varier le plancher et la taille de "
            "population à budget constant. Ses minima descriptifs (%s) ne sont "
            "pas utilisés pour retuner les paramètres nominaux." % "; ".join(mu_lines))
    slow_count = sum(
        float(summary[(p, "game")]["seconds_mean"])
        > float(summary[(p, "fixed")]["seconds_mean"]) for p in names)
    lines.append(
        "Le jeu corrigé prend plus de temps que le GA fixe dans %s. "
        "La normalisation rend les écarts de récompense visibles, "
        "mais ne garantit pas une meilleure solution; les résultats et les "
        "tests appariés restent propres à ces instances et budgets." % cas(slow_count))
    return "\n\n".join(lines)


def update_report() -> None:
    """Remplace les tableaux encadrés par leurs valeurs issues des résultats."""
    summary = read_rows(RESULTS / "summary.csv")
    tests = read_rows(RESULTS / "wilcoxon.csv")
    sensitivity = read_rows(RESULTS / "sensitivity_runs.csv")
    document = REPORT.read_text(encoding="utf-8")
    document = _replace_section(document, "AUTO_MAIN_TABLE",
                                render_main_table(summary))
    document = _replace_section(document, "AUTO_WILCOXON_TABLE",
                                render_wilcoxon_table(tests))
    document = _replace_section(document, "AUTO_RASTRIGIN_SENS",
                                render_sensitivity_table(sensitivity, "rastrigin"))
    document = _replace_section(document, "AUTO_TSP20_SENS",
                                render_sensitivity_table(sensitivity, "tsp20"))
    document = _replace_section(document, "AUTO_CAMPAIGN_COUNTS",
                                render_campaign_facts())
    high_summary_path = RESULTS / "high_budget_summary.csv"
    if high_summary_path.exists():
        high_summary = read_rows(high_summary_path)
        document = _replace_section(document, "AUTO_HIGH_BUDGET",
                                    render_high_budget_table(high_summary))
    ablation_summary_path = RESULTS / "ablation_summary.csv"
    if ablation_summary_path.exists():
        ablation_summary = read_rows(ablation_summary_path)
        document = _replace_section(
            document, "AUTO_FOUR_METHODS",
            render_four_method_table(summary, ablation_summary))
        document = _replace_section(
            document, "AUTO_ABLATION_WILCOXON",
            render_ablation_wilcoxon(read_rows(RESULTS / "ablation_wilcoxon.csv")))
        diagnostics = read_rows(RESULTS / "game_diagnostics.csv")
        document = _replace_section(document, "AUTO_GAME_DIAGNOSTICS",
                                    render_diagnostic_table(diagnostics))
    mu_population_path = RESULTS / "mu_population_summary.csv"
    mu_population = []
    if mu_population_path.exists():
        mu_population = read_rows(mu_population_path)
        document = _replace_section(document, "AUTO_MU_POPULATION",
                                    render_mu_population_table(mu_population))
    document = _replace_section(
        document, "AUTO_DISCUSSION",
        render_discussion(
            read_rows(RESULTS / "runs.csv"), summary, tests,
            read_rows(high_summary_path) if high_summary_path.exists() else [],
            read_rows(RESULTS / "high_budget_wilcoxon.csv")
            if (RESULTS / "high_budget_wilcoxon.csv").exists() else [],
            read_rows(ablation_summary_path) if ablation_summary_path.exists() else [],
            read_rows(RESULTS / "ablation_wilcoxon.csv")
            if (RESULTS / "ablation_wilcoxon.csv").exists() else [],
            read_rows(RESULTS / "game_diagnostics.csv")
            if (RESULTS / "game_diagnostics.csv").exists() else [],
            sensitivity, mu_population))
    REPORT.write_text(document, encoding="utf-8")
