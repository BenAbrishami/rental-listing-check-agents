"""Planner -> workers in parallel -> judge, built with LangGraph."""

from __future__ import annotations

import operator
import re
from typing import Annotated, Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from .checks import Finding, check_facts, check_money, check_wording

Worker = Callable[[str], list[Finding]]
DEFAULT_WORKERS: dict[str, Worker] = {"facts": check_facts, "money": check_money, "wording": check_wording}
ATTEMPTS = 2


class State(TypedDict, total=False):
    advert: str
    plan: list[str]
    # Workers finish at the same time, so their results are added together, not overwritten.
    findings: Annotated[list[Finding], operator.add]
    failed: Annotated[list[str], operator.add]
    report: dict


class Job(TypedDict):
    name: str
    advert: str


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def build(workers: dict[str, Worker] | None = None):
    workers = workers or DEFAULT_WORKERS

    def planner(state: State) -> State:
        """Choose the checks. Sums are only worth checking if the advert has a price."""
        plan = [n for n in workers if n != "money" or "£" in state["advert"]]
        return {"plan": plan}

    def hand_out(state: State) -> list[Send]:
        return [Send("worker", {"name": name, "advert": state["advert"]}) for name in state["plan"]]

    def worker(job: Job) -> State:
        """Try twice. A failure is recorded so it can never look like a pass."""
        error = ""
        for _ in range(ATTEMPTS):
            try:
                return {"findings": workers[job["name"]](job["advert"])}
            except Exception as exc:  # One broken worker must not stop the others.
                error = type(exc).__name__
        return {"failed": [f"{job['name']} ({error})"]}

    def judge(state: State) -> State:
        """Drop findings with invented quotes and duplicates, then decide."""
        advert = _squash(state["advert"])
        kept, rejected, seen = [], [], set()
        for finding in state.get("findings", []):
            if finding.quote and _squash(finding.quote) not in advert:
                rejected.append(finding)
            elif finding.code not in seen:
                seen.add(finding.code)
                kept.append(finding)
        failed = state.get("failed", [])
        verdict = "incomplete" if failed else "review" if kept else "no issues found"
        kept.sort(key=lambda f: (f.worker, f.code))
        return {"report": {"verdict": verdict, "findings": kept, "not_checked": failed, "rejected": rejected}}

    graph = StateGraph(State)
    for node in (planner, worker, judge):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "planner")
    graph.add_conditional_edges("planner", hand_out, ["worker"])
    graph.add_edge("worker", "judge")
    graph.add_edge("judge", END)
    return graph.compile()


def check(advert: str, workers: dict[str, Worker] | None = None) -> dict:
    return build(workers).invoke({"advert": advert})["report"]
