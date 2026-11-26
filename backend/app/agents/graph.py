"""
============================================
LangGraph Multi-Agent Classification Graph
============================================
Assembles and compiles the StateGraph workflow for challenge classification,
SOC Lead judging, specialist routing, and strategy formulation.
============================================
"""

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents.nodes.classifier import classifier_agent_node
from app.agents.nodes.confidence_evaluator import confidence_evaluator_node
from app.agents.nodes.evidence_reader import evidence_reader_node
from app.agents.nodes.judge import judge_agent_node
from app.agents.nodes.specialist_selector import specialist_selector_node
from app.agents.nodes.store_result import store_result_node
from app.agents.nodes.strategy_planner import strategy_planner_node
from app.agents.state import ClassificationState


def build_classification_graph() -> Any:
    """
    Constructs and compiles the StateGraph workflow for CTF challenge triage.
    Pipeline:
      START
        ↓
      Evidence Reader
        ↓
      Challenge Classifier Agent
        ↓
      Confidence Evaluator
        ↓
      SOC Lead Judge Agent
        ↓
      Specialist Agent Selection
        ↓
      Solution Strategy Planner
        ↓
      Store Decision
        ↓
      END
    """
    workflow = StateGraph(ClassificationState)

    # Register Nodes
    workflow.add_node("evidence_reader", evidence_reader_node)
    workflow.add_node("classifier", classifier_agent_node)
    workflow.add_node("confidence_evaluator", confidence_evaluator_node)
    workflow.add_node("judge", judge_agent_node)
    workflow.add_node("specialist_selector", specialist_selector_node)
    workflow.add_node("strategy_planner", strategy_planner_node)
    workflow.add_node("store_result", store_result_node)

    # Wire Edges
    workflow.add_edge(START, "evidence_reader")
    workflow.add_edge("evidence_reader", "classifier")
    workflow.add_edge("classifier", "confidence_evaluator")
    workflow.add_edge("confidence_evaluator", "judge")
    workflow.add_edge("judge", "specialist_selector")
    workflow.add_edge("specialist_selector", "strategy_planner")
    workflow.add_edge("strategy_planner", "store_result")
    workflow.add_edge("store_result", END)

    return workflow.compile()


# Singleton compiled graph instance
classification_pipeline = build_classification_graph()
