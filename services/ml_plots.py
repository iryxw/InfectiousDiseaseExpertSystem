"""Static, offline ML result figures. No pyplot/global GUI backend."""
from pathlib import Path
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg


def save(figure, path):
    FigureCanvasAgg(figure)
    figure.savefig(path, dpi=145, bbox_inches="tight")


def plot_report(report, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    labels = report["labels"]
    for name, result in report["comparison"].items():
        fig = Figure(figsize=(12, 10))
        ax = fig.subplots()
        matrix = np.asarray(result["test"]["confusion_matrix"])
        image = ax.imshow(matrix, cmap="Blues", vmin=0)
        ax.set(xticks=range(15), yticks=range(15), xticklabels=labels, yticklabels=labels,
               xlabel="Предсказанный класс", ylabel="Целевой класс генератора",
               title=f"{name} · синтетический тест · строки: истина, столбцы: прогноз")
        ax.tick_params(axis="x", labelrotation=90, labelsize=8)
        ax.tick_params(axis="y", labelsize=8)
        for (i, j), value in np.ndenumerate(matrix):
            ax.text(j, i, str(value), ha="center", va="center", fontsize=7,
                    color="white" if value > matrix.max() / 2 else "black")
        fig.colorbar(image, ax=ax, label="Число учебных случаев")
        save(fig, directory / f"confusion-{name}.png")
    fig = Figure(figsize=(10, 5))
    ax = fig.subplots()
    keys = ["accuracy", "precision_macro", "recall_macro", "f1_macro"]
    for i, (name, result) in enumerate(report["comparison"].items()):
        ax.bar(np.arange(4) + (i - .5) * .32, [result["test"][k] for k in keys], width=.32, label=name)
    ax.axhline(report["baseline_test"]["accuracy"], color="gray", ls="--", label="Dummy: accuracy")
    ax.set(xticks=range(4), xticklabels=["Accuracy", "Precision macro", "Recall macro", "F1 macro"],
           ylim=(0, 1), title="Сравнение на одном синтетическом тесте · не клиническая оценка")
    ax.legend()
    save(fig, directory / "comparison.png")
    for name, features in report["validation_importance"].items():
        top = sorted(features, key=lambda row: row["mean"], reverse=True)[:15][::-1]
        fig = Figure(figsize=(11, 7))
        ax = fig.subplots()
        ax.barh([r["feature"] for r in top], [r["mean"] for r in top], xerr=[r["std"] for r in top], color="#087f79")
        ax.set(xlabel="Падение macro-F1 при перестановке, среднее ± SD (3 повтора)",
               title=f"{name} · важность на синтетической валидации\nЗависимость модели от признака, не медицинская значимость")
        save(fig, directory / f"importance-{name}.png")
