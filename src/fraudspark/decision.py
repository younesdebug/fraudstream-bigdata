"""Comparaison des seuils sur des comptages agrégés, sans dépendance Spark."""
from math import isfinite


def metrics(threshold, tp, fp, positives, miss_cost=10, review_cost=1):
    if not all(isfinite(c) and c > 0 for c in (miss_cost, review_cost)):
        raise ValueError("Les coûts doivent être positifs et finis")
    if not (0 <= tp <= positives and fp >= 0 and 0 <= threshold <= 1):
        raise ValueError("Comptages ou seuil incohérents")
    fn = positives - tp
    return dict(seuil=threshold, tp=tp, fp=fp, fn=fn,
                precision=tp / (tp + fp) if tp + fp else 0.,
                rappel=tp / positives if positives else 0.,
                f1=2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.,
                cout=fp * review_cost + fn * miss_cost)


def select(rows, objective="f1"):
    if objective not in ("f1", "cout"):
        raise ValueError("Objectif inconnu")
    if not rows or not rows[0]["tp"] + rows[0]["fn"]:
        raise ValueError("Validation vide ou sans fraude")
    if objective == "cout":
        return min(rows, key=lambda r: (r["cout"], -r["f1"], r["seuil"]))
    return max(rows, key=lambda r: (r["f1"], -r["seuil"]))


if __name__ == "__main__":
    # Exemple pédagogique distinct des mesures de référence.
    for ratio in (1, 10, 50):
        rows = [metrics(t, tp, fp, 20, ratio) for t, tp, fp in
                [(0.4, 20, 60), (0.6, 18, 12), (0.8, 15, 2)]]
        winner = select(rows, "cout")
        print(f"FN/FP = {ratio:2} | seuil F1 = {select(rows)['seuil']} | "
              f"seuil coût = {winner['seuil']} | coût = {winner['cout']}")
