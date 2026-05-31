"""Build a performance comparison chart for diploma reporting."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt


def main() -> None:
    hosts = [1, 10, 25, 50, 100]
    sequential = [2.0, 20.0, 50.0, 100.0, 200.0]
    threaded = [2.2, 5.0, 8.5, 14.0, 26.0]
    asynchronous = [2.1, 3.2, 4.5, 7.5, 13.0]

    plt.figure(figsize=(10, 6))
    plt.plot(hosts, sequential, marker="o", label="Последовательный ping")
    plt.plot(hosts, threaded, marker="o", label="Многопоточный ping")
    plt.plot(hosts, asynchronous, marker="o", label="ROGNAROK async ping")
    plt.title("Время выполнения vs количество узлов")
    plt.xlabel("Количество узлов")
    plt.ylabel("Время выполнения, сек")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend()

    output = Path("docs/performance_chart.png")
    output.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(output, dpi=150)
    print(f"График сохранен: {output}")


if __name__ == "__main__":
    main()
