"""Campagne principale et sensibilité, avec sauvegarde incrémentale."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Dict, Iterable, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.base_algo import GeneticAlgorithm
from src.problems import make_continuous, make_tsp, make_tsplib_berlin52


RESULTS = ROOT / "results"
MAIN_FILE = RESULTS / "runs.csv"
HISTORY_FILE = RESULTS / "history.csv"
SENS_FILE = RESULTS / "sensitivity_runs.csv"
SENS_HISTORY_FILE = RESULTS / "sensitivity_history.csv"
HIGH_FILE = RESULTS / "high_budget_runs.csv"
HIGH_HISTORY_FILE = RESULTS / "high_budget_history.csv"
ABLATION_FILE = RESULTS / "ablation_runs.csv"
ABLATION_HISTORY_FILE = RESULTS / "ablation_history.csv"
MU_POP_FILE = RESULTS / "mu_population_runs.csv"
MU_POP_HISTORY_FILE = RESULTS / "mu_population_history.csv"
SINGLE_FILE = RESULTS / "single_operator_runs.csv"
SINGLE_HISTORY_FILE = RESULTS / "single_operator_history.csv"
POP10_FILE = RESULTS / "population10_runs.csv"
POP10_HISTORY_FILE = RESULTS / "population10_history.csv"

MAIN_PROBLEMS = [
    ("rastrigin10", lambda: make_continuous("rastrigin", 10)),
    ("rosenbrock10", lambda: make_continuous("rosenbrock", 10)),
    ("tsp20", lambda: make_tsp(20, 20261123)),
    ("berlin52", make_tsplib_berlin52),
]
SENSITIVITY_PROBLEMS = [
    ("rastrigin10", lambda: make_continuous("rastrigin", 10)),
    ("tsp20", lambda: make_tsp(20, 20261123)),
]


def configure_result_dir(path: Path) -> None:
    """Redirige les sorties (utilisé par le contrôle rapide isolé)."""
    global RESULTS, MAIN_FILE, HISTORY_FILE, SENS_FILE, SENS_HISTORY_FILE
    global HIGH_FILE, HIGH_HISTORY_FILE, ABLATION_FILE, ABLATION_HISTORY_FILE
    global MU_POP_FILE, MU_POP_HISTORY_FILE, SINGLE_FILE, SINGLE_HISTORY_FILE, POP10_FILE, POP10_HISTORY_FILE
    RESULTS = path
    RESULTS.mkdir(parents=True, exist_ok=True)
    MAIN_FILE = RESULTS / "runs.csv"
    HISTORY_FILE = RESULTS / "history.csv"
    SENS_FILE = RESULTS / "sensitivity_runs.csv"
    SENS_HISTORY_FILE = RESULTS / "sensitivity_history.csv"
    HIGH_FILE = RESULTS / "high_budget_runs.csv"
    HIGH_HISTORY_FILE = RESULTS / "high_budget_history.csv"
    ABLATION_FILE = RESULTS / "ablation_runs.csv"
    ABLATION_HISTORY_FILE = RESULTS / "ablation_history.csv"
    MU_POP_FILE = RESULTS / "mu_population_runs.csv"
    MU_POP_HISTORY_FILE = RESULTS / "mu_population_history.csv"
    SINGLE_FILE = RESULTS / "single_operator_runs.csv"
    SINGLE_HISTORY_FILE = RESULTS / "single_operator_history.csv"
    POP10_FILE = RESULTS / "population10_runs.csv"
    POP10_HISTORY_FILE = RESULTS / "population10_history.csv"

def write_header(path: Path, fields: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        csv.DictWriter(stream, fieldnames=fields).writeheader()


def append_rows(path: Path, fields: List[str], rows: Iterable[Dict[str, object]]) -> None:
    with path.open("a", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writerows(rows)
        stream.flush()


RUN_FIELDS = ["problem", "algorithm", "seed", "evaluations", "best",
              "mean_population", "success", "target", "evals_to_target", "seconds",
              "learning_rate", "congestion", "probability_floor", "reward_scaling",
              "population_size", "budget"]
HISTORY_FIELDS = ["problem", "algorithm", "seed", "evaluations", "generation",
                  "best", "mean", "p0", "p1", "use0", "use1",
                  "r0_raw", "r1_raw", "improved_frac", "learning_rate",
                  "congestion", "probability_floor", "reward_scaling",
                  "population_size", "budget"]


def problem_instances(problems):
    """Construit les objets une fois et sérialise les coordonnées TSP."""
    instances = {}
    metadata_path = RESULTS / "instances.json"
    if metadata_path.exists():
        with metadata_path.open(encoding="utf-8") as stream:
            tsp_metadata = json.load(stream)
    else:
        tsp_metadata = {}
    current_names = {name for name, _factory in MAIN_PROBLEMS + SENSITIVITY_PROBLEMS}
    tsp_metadata = {name: value for name, value in tsp_metadata.items()
                    if name in current_names}
    for name, factory in problems:
        problem = factory()
        instances[name] = problem
        if problem.kind == "tsp":
            tsp_metadata[name] = {
                "coordinates": problem.coordinates.tolist(),
                "instance_seed": problem.instance_seed,
                "source": problem.source,
                "round_distances": problem.round_distances,
                "target_nearest_neighbor": problem.target,
            }
    if tsp_metadata:
        with metadata_path.open("w", encoding="utf-8") as stream:
            json.dump(tsp_metadata, stream, indent=2, ensure_ascii=False)
    return instances


def execute(problem, algorithm: str, seed: int, budget: int,
            population: int, eta: float = 0.35, rho: float = 0.25,
            mu: float = 0.10, reward_scaling: str = None):
    solver = GeneticAlgorithm(
        population_size=population, evaluation_budget=budget, seed=seed,
        target=problem.target, algorithm=algorithm, learning_rate=eta,
        congestion=rho, probability_floor=mu, reward_scaling=reward_scaling)
    result = solver.run(problem)
    history = result.pop("history")
    for row in history:
        row["problem"] = problem.name
        row["algorithm"] = algorithm
        row["seed"] = seed
        row["learning_rate"] = eta
        row["congestion"] = rho
        row["probability_floor"] = mu
        row["reward_scaling"] = solver.reward_scaling
        row["population_size"] = population
        row["budget"] = budget
    result.update({
        "learning_rate": eta, "congestion": rho, "probability_floor": mu,
        "reward_scaling": solver.reward_scaling,
        "population_size": population, "budget": budget,
    })
    return result, history


def run_main(problems, seeds: List[int], budget: int, population: int):
    write_header(MAIN_FILE, RUN_FIELDS)
    write_header(HISTORY_FILE, HISTORY_FIELDS)
    instances = problem_instances(problems)
    configs = [(name, algorithm, seed)
               for name in instances
               for algorithm in ("fixed", "roulette", "game")
               for seed in seeds]
    total = len(configs)
    for index, (name, algorithm, seed) in enumerate(configs, start=1):
        problem = instances[name]
        result, history = execute(problem, algorithm, seed, budget, population)
        append_rows(MAIN_FILE, RUN_FIELDS, [result])
        append_rows(HISTORY_FILE, HISTORY_FIELDS, history)
        print("%s %s seed=%d best=%.8g (%d/%d)" %
              (name, algorithm, seed, result["best"], index, total), flush=True)


def run_sensitivity(problems, seeds: List[int], budget: int, population: int):
    write_header(SENS_FILE, RUN_FIELDS)
    write_header(SENS_HISTORY_FILE, HISTORY_FIELDS)
    instances = problem_instances(problems)
    etas = (0.15, 0.35, 0.65, 2.0, 5.0, 10.0)
    rhos = (0.0, 0.25, 0.5)
    configs = [(name, eta, rho, seed)
               for name in instances
               for eta in etas for rho in rhos for seed in seeds]
    total = len(configs)
    for index, (name, eta, rho, seed) in enumerate(configs, start=1):
        result, history = execute(instances[name], "game", seed, budget,
                                  population, eta, rho)
        append_rows(SENS_FILE, RUN_FIELDS, [result])
        append_rows(SENS_HISTORY_FILE, HISTORY_FIELDS, history)
        print("sens %s eta=%.2f rho=%.2f seed=%d best=%.8g (%d/%d)" %
              (name, eta, rho, seed, result["best"], index, total), flush=True)


def run_high_budget(problems, seeds: List[int], budget: int, population: int):
    """Répète les comparaisons principales avec un budget élargi."""
    write_header(HIGH_FILE, RUN_FIELDS)
    write_header(HIGH_HISTORY_FILE, HISTORY_FIELDS)
    instances = problem_instances(problems)
    configs = [(name, algorithm, seed)
               for name in instances
               for algorithm in ("fixed", "roulette", "game")
               for seed in seeds]
    total = len(configs)
    for index, (name, algorithm, seed) in enumerate(configs, start=1):
        result, history = execute(instances[name], algorithm, seed, budget,
                                  population)
        append_rows(HIGH_FILE, RUN_FIELDS, [result])
        append_rows(HIGH_HISTORY_FILE, HISTORY_FIELDS, history)
        print("24000 %s %s seed=%d best=%.8g (%d/%d)" %
              (name, algorithm, seed, result["best"], index, total), flush=True)


def run_ablation(problems, seeds: List[int], budget: int, population: int):
    """Compare l'ancien jeu et le jeu normalisé, à graines appariées."""
    write_header(ABLATION_FILE, RUN_FIELDS)
    write_header(ABLATION_HISTORY_FILE, HISTORY_FIELDS)
    instances = problem_instances(problems)
    configs = [(name, algorithm, seed)
               for name in instances
               for algorithm in ("game_legacy", "game")
               for seed in seeds]
    total = len(configs)
    for index, (name, algorithm, seed) in enumerate(configs, start=1):
        result, history = execute(instances[name], algorithm, seed, budget,
                                  population)
        append_rows(ABLATION_FILE, RUN_FIELDS, [result])
        append_rows(ABLATION_HISTORY_FILE, HISTORY_FIELDS, history)
        print("ablation %s %s seed=%d best=%.8g (%d/%d)" %
              (name, algorithm, seed, result["best"], index, total), flush=True)


def run_mu_population_sensitivity(
        problems, seeds: List[int], budget: int, floor_values=(0.05, 0.10, 0.20),
        populations=(10, 30, 60)):
    """Teste mu et taille de population en gardant le budget d'évaluations fixe."""
    write_header(MU_POP_FILE, RUN_FIELDS)
    write_header(MU_POP_HISTORY_FILE, HISTORY_FIELDS)
    instances = problem_instances(problems)
    configs = [(name, mu, population, seed)
               for name in instances for mu in floor_values
               for population in populations for seed in seeds]
    total = len(configs)
    for index, (name, mu, population, seed) in enumerate(configs, start=1):
        result, history = execute(instances[name], "game", seed, budget,
                                  population, eta=0.35, rho=0.25, mu=mu)
        append_rows(MU_POP_FILE, RUN_FIELDS, [result])
        append_rows(MU_POP_HISTORY_FILE, HISTORY_FIELDS, history)
        print("mu/pop %s mu=%.2f pop=%d seed=%d best=%.8g (%d/%d)" %
              (name, mu, population, seed, result["best"], index, total),
              flush=True)



def run_single_operator_references(problems, seeds: List[int], budget: int, population: int):
    """Références déterministes à opérateur unique, appariées par graine."""
    write_header(SINGLE_FILE, RUN_FIELDS)
    write_header(SINGLE_HISTORY_FILE, HISTORY_FIELDS)
    instances = problem_instances(problems)
    configs = [(name, algorithm, seed)
               for name in instances
               for algorithm in ("local_only", "exploratory_only")
               for seed in seeds]
    for index, (name, algorithm, seed) in enumerate(configs, start=1):
        result, history = execute(instances[name], algorithm, seed, budget, population)
        append_rows(SINGLE_FILE, RUN_FIELDS, [result])
        append_rows(SINGLE_HISTORY_FILE, HISTORY_FIELDS, history)
        print("single %s %s seed=%d best=%.8g (%d/%d)" %
              (name, algorithm, seed, result["best"], index, len(configs)), flush=True)


def run_population10(problems, seeds: List[int], budget: int):
    """Campagne principale complémentaire avec population de 10 individus."""
    if not POP10_FILE.exists():
        write_header(POP10_FILE, RUN_FIELDS)
    if not POP10_HISTORY_FILE.exists():
        write_header(POP10_HISTORY_FILE, HISTORY_FIELDS)
    instances = problem_instances(problems)
    algorithms = ("fixed", "roulette", "game")
    configs = [(instances[name].name, algorithm, seed) for name in instances
               for algorithm in algorithms for seed in seeds]
    name_by_problem = {instances[name].name: name for name in instances}
    with POP10_FILE.open(newline="", encoding="utf-8") as stream:
        completed = {(r["problem"], r["algorithm"], int(r["seed"]))
                     for r in csv.DictReader(stream)}
    configs = [c for c in configs if c not in completed]
    for index, (name, algorithm, seed) in enumerate(configs, start=1):
        result, history = execute(instances[name_by_problem[name]], algorithm, seed, budget, 10)
        append_rows(POP10_FILE, RUN_FIELDS, [result])
        append_rows(POP10_HISTORY_FILE, HISTORY_FIELDS, history)
        print("pop10 %s %s seed=%d best=%.8g (%d/%d)" %
              (name, algorithm, seed, result["best"], index, len(configs)), flush=True)



def run_second_tsp_instance(seeds: List[int], budget: int = 2400, population: int = 30):
    """Instance TSP synthétique indépendante, avec une seconde graine de coordonnées."""
    from dataclasses import replace
    path = RESULTS / "second_tsp_runs.csv"
    hist_path = RESULTS / "second_tsp_history.csv"
    write_header(path, RUN_FIELDS); write_header(hist_path, HISTORY_FIELDS)
    problem = replace(make_tsp(20, 20261206), name="tsp20_alt")
    metadata = {"name": problem.name, "coordinates": problem.coordinates.tolist(),
                "instance_seed": problem.instance_seed, "source": problem.source,
                "round_distances": problem.round_distances,
                "target_nearest_neighbor": problem.target}
    with (RESULTS / "second_tsp_instance.json").open("w", encoding="utf-8") as stream:
        json.dump(metadata, stream, indent=2, ensure_ascii=False)
    for index,(algorithm,seed) in enumerate(
            [(a,s) for a in ("fixed","roulette","game") for s in seeds],1):
        result,history=execute(problem,algorithm,seed,budget,population)
        append_rows(path,RUN_FIELDS,[result]); append_rows(hist_path,HISTORY_FIELDS,history)
        print("second TSP %s seed=%d (%d/%d)"%(algorithm,seed,index,3*len(seeds)),flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true",
                        help="contrôle réduit de bout en bout")
    parser.add_argument("--skip-sensitivity", action="store_true")
    parser.add_argument("--skip-high-budget", action="store_true")
    args = parser.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    if args.quick:
        configure_result_dir(ROOT / "results" / "quick")
        run_main(MAIN_PROBLEMS[:1] + MAIN_PROBLEMS[2:3],
                 [11, 22, 33], 240, 12)
        # Une configuration minimale valide le chemin de la sensibilité.
        write_header(SENS_FILE, RUN_FIELDS)
        write_header(SENS_HISTORY_FILE, HISTORY_FIELDS)
        problem = make_continuous("rastrigin", 10)
        result, history = execute(problem, "game", 11, 240, 12, 0.35, 0.25)
        append_rows(SENS_FILE, RUN_FIELDS, [result])
        append_rows(SENS_HISTORY_FILE, HISTORY_FIELDS, history)
        quick_problems = MAIN_PROBLEMS[:1] + MAIN_PROBLEMS[2:3]
        run_ablation(quick_problems, [11, 22, 33], 240, 12)
        run_mu_population_sensitivity(
            quick_problems, [11], 240, floor_values=(0.10,), populations=(12,))
        from experiments import analysis
        analysis.RESULTS = RESULTS
        analysis.main()
        print("Contrôle rapide terminé.", flush=True)
        return
    seeds = list(range(1001, 1031))
    run_main(MAIN_PROBLEMS, seeds, 2400, 30)
    if not args.skip_sensitivity:
        run_sensitivity(SENSITIVITY_PROBLEMS, seeds, 2400, 30)
    if not args.skip_high_budget:
        run_high_budget(MAIN_PROBLEMS, seeds, 24000, 30)
    run_ablation(MAIN_PROBLEMS, seeds, 2400, 30)
    run_mu_population_sensitivity(SENSITIVITY_PROBLEMS, seeds, 2400)
    run_single_operator_references(MAIN_PROBLEMS, seeds, 2400, 30)
    run_population10(MAIN_PROBLEMS, seeds, 2400)
    run_second_tsp_instance(seeds, 2400, 30)
    from experiments import analysis
    analysis.main()
    print("Campagne et analyse terminées.", flush=True)


if __name__ == "__main__":
    main()
