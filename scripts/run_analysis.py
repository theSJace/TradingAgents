#!/usr/bin/env python3
"""Headless entry point for running TradingAgents analysis via CLI args.

This script bypasses all interactive prompts and accepts every parameter
as a command-line argument, making it suitable for scheduled execution
(e.g. Trigger.dev, cron, CI/CD).

Usage:
    python scripts/run_analysis.py SPY 2026-05-01 \
        --analysts market,news,fundamentals \
        --provider openai \
        --deep-think gpt-5.4 \
        --quick-think gpt-5.4-mini \
        --research-depth 1 \
        --output-dir ./reports
"""

import os
from pathlib import Path

# Load .env before any imports that depend on env vars
from dotenv import load_dotenv

# Determine project root (two levels up from this file)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load .env files from project root explicitly
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT / ".env.enterprise", override=False)

import argparse
import json
import sys
from datetime import datetime

# Ensure project root is on PYTHONPATH so imports resolve
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.default_config import DEFAULT_CONFIG


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run TradingAgents analysis headlessly",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    # Required
    parser.add_argument("ticker", help="Stock ticker symbol (e.g. SPY, AAPL)")
    parser.add_argument(
        "date",
        nargs="?",
        default=datetime.now().strftime("%Y-%m-%d"),
        help="Analysis date in YYYY-MM-DD format (default: today)",
    )

    # Analyst selection
    parser.add_argument(
        "--analysts",
        default="market,social,news,fundamentals",
        help="Comma-separated list of analysts to run",
    )

    # LLM provider
    parser.add_argument(
        "--provider",
        default="openai",
        choices=["openai", "anthropic", "google", "azure", "xai", "deepseek", "qwen", "glm", "zai", "ollama", "openrouter"],
        help="LLM provider",
    )
    parser.add_argument(
        "--backend-url",
        default=None,
        help="Custom backend/base URL for the provider",
    )
    parser.add_argument(
        "--deep-think",
        default="gpt-5.4",
        help="Model name for deep-thinking agents",
    )
    parser.add_argument(
        "--quick-think",
        default="gpt-5.4-mini",
        help="Model name for quick-thinking agents",
    )

    # Provider-specific thinking configuration
    parser.add_argument(
        "--google-thinking-level",
        default=None,
        help="Gemini thinking level (high, minimal, etc.)",
    )
    parser.add_argument(
        "--openai-reasoning-effort",
        default=None,
        help="OpenAI reasoning effort (medium, high, low)",
    )
    parser.add_argument(
        "--anthropic-effort",
        default=None,
        help="Anthropic effort level (high, medium, low)",
    )

    # Research depth
    parser.add_argument(
        "--research-depth",
        type=int,
        default=1,
        help="Number of debate rounds for research and risk teams",
    )

    # Output
    parser.add_argument(
        "--output-dir",
        default="./reports",
        help="Directory to save reports",
    )
    parser.add_argument(
        "--output-language",
        default="English",
        help="Language for analyst reports and final decision",
    )

    # Checkpointing
    parser.add_argument(
        "--checkpoint",
        action="store_true",
        help="Enable checkpoint/resume for long runs",
    )

    # Debug
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Print streaming output to stdout",
    )

    return parser.parse_args()


def build_config(args: argparse.Namespace) -> dict:
    """Merge CLI args into DEFAULT_CONFIG."""
    config = DEFAULT_CONFIG.copy()

    config["llm_provider"] = args.provider.lower()
    config["deep_think_llm"] = args.deep_think
    config["quick_think_llm"] = args.quick_think
    config["backend_url"] = args.backend_url
    config["max_debate_rounds"] = args.research_depth
    config["max_risk_discuss_rounds"] = args.research_depth
    config["output_language"] = args.output_language
    config["checkpoint_enabled"] = args.checkpoint
    config["results_dir"] = args.output_dir

    if args.google_thinking_level:
        config["google_thinking_level"] = args.google_thinking_level
    if args.openai_reasoning_effort:
        config["openai_reasoning_effort"] = args.openai_reasoning_effort
    if args.anthropic_effort:
        config["anthropic_effort"] = args.anthropic_effort

    return config


def run_analysis(args: argparse.Namespace) -> dict:
    """Execute the TradingAgents graph and return the final state."""
    selected_analysts = [a.strip().lower() for a in args.analysts.split(",") if a.strip()]
    config = build_config(args)

    graph = TradingAgentsGraph(
        selected_analysts=selected_analysts,
        debug=args.debug,
        config=config,
    )

    final_state, signal = graph.propagate(args.ticker, args.date)

    return final_state, signal


def save_report(final_state: dict, ticker: str, date: str, output_dir: str) -> Path:
    """Save a consolidated markdown report."""
    out = Path(output_dir) / f"{ticker}_{date}_analysis.md"
    out.parent.mkdir(parents=True, exist_ok=True)

    sections = []

    # Header
    sections.append(f"# Trading Analysis Report: {ticker}\n")
    sections.append(f"**Date:** {date}  \n**Generated:** {datetime.now().isoformat()}\n")

    # Analyst reports
    analyst_map = {
        "market_report": "Market Analysis",
        "sentiment_report": "Social Sentiment",
        "news_report": "News Analysis",
        "fundamentals_report": "Fundamentals Analysis",
    }
    for key, title in analyst_map.items():
        if final_state.get(key):
            sections.append(f"## {title}\n\n{final_state[key]}\n")

    # Research team
    if final_state.get("investment_debate_state"):
        debate = final_state["investment_debate_state"]
        sections.append("## Research Team Decision\n")
        if debate.get("bull_history"):
            sections.append(f"### Bull Researcher\n\n{debate['bull_history']}\n")
        if debate.get("bear_history"):
            sections.append(f"### Bear Researcher\n\n{debate['bear_history']}\n")
        if debate.get("judge_decision"):
            sections.append(f"### Research Manager\n\n{debate['judge_decision']}\n")

    # Trading team
    if final_state.get("trader_investment_plan"):
        sections.append(f"## Trading Team Plan\n\n{final_state['trader_investment_plan']}\n")

    # Risk & Portfolio
    if final_state.get("risk_debate_state"):
        risk = final_state["risk_debate_state"]
        sections.append("## Risk Management Decision\n")
        if risk.get("aggressive_history"):
            sections.append(f"### Aggressive Analyst\n\n{risk['aggressive_history']}\n")
        if risk.get("conservative_history"):
            sections.append(f"### Conservative Analyst\n\n{risk['conservative_history']}\n")
        if risk.get("neutral_history"):
            sections.append(f"### Neutral Analyst\n\n{risk['neutral_history']}\n")
        if risk.get("judge_decision"):
            sections.append(f"## Portfolio Manager Decision\n\n{risk['judge_decision']}\n")

    out.write_text("\n".join(sections), encoding="utf-8")
    return out


def main():
    args = parse_args()

    print(f"[TradingAgents] Starting analysis for {args.ticker} on {args.date}")
    print(f"  Analysts: {args.analysts}")
    print(f"  Provider: {args.provider}")
    print(f"  Research depth: {args.research_depth}")

    final_state, signal = run_analysis(args)

    # Save report
    report_path = save_report(final_state, args.ticker, args.date, args.output_dir)
    print(f"[TradingAgents] Report saved: {report_path}")

    # Print signal summary
    print(f"[TradingAgents] Signal: {signal}")

    # Also emit JSON for downstream consumers
    result = {
        "ticker": args.ticker,
        "date": args.date,
        "signal": signal,
        "report_path": str(report_path),
        "final_trade_decision": final_state.get("final_trade_decision", ""),
    }
    print(json.dumps(result))

    return result


if __name__ == "__main__":
    main()
