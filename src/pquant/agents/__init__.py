"""Research agents.

V1 is a deterministic LangGraph over the backtest whitelist.
V2 P5 adds Supervisor, Data, Feature, Alpha, Risk, Validation, and Execution.
Both refuse live orders. P5 quotes published P2 artifacts in offline mode.
"""

from pquant.agents.p5_workflow import run_p5_research
from pquant.agents.workflow import run_research

__all__ = ["run_p5_research", "run_research"]
