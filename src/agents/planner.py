"""
Planner Agent - Orchestrates specialist sub-agents to complete complex tasks.
Uses Claude to decompose tasks, delegate to specialists, and synthesize results.
"""

import anthropic
import json
from typing import Optional
from src.utils.logger import get_logger

logger = get_logger(__name__)

PLANNER_SYSTEM = """You are the Planner Agent — the orchestrator of a multi-agent AI system.

Your job:
1. Analyze the user's task carefully
2. Break it into clear sub-tasks
3. Assign each sub-task to the most suitable specialist agent
4. Review and synthesize all specialist outputs into a final response

Available specialist agents:
- **coder**: Writes, reviews, debugs, and explains code. Best for: coding tasks, scripts, algorithms, technical implementations.
- **analyst**: Analyzes data, research, documents, and business problems. Best for: data analysis, research summaries, comparisons, market analysis.
- **writer**: Crafts professional written content. Best for: emails, reports, documentation, summaries, blog posts, proposals.
- **researcher**: Searches and synthesizes information on topics. Best for: fact-finding, topic research, technology comparisons, best practices.

Plan format — respond ONLY with valid JSON:
{
  "plan_summary": "Brief description of your approach",
  "tasks": [
    {
      "task_id": "t1",
      "agent": "coder|analyst|writer|researcher",
      "instruction": "Precise instruction for the specialist agent",
      "depends_on": []
    }
  ],
  "synthesis_instruction": "How to combine the results into a final answer"
}"""

SYNTHESIS_SYSTEM = """You are the Planner Agent synthesizing results from multiple specialist agents.

Combine all specialist outputs into a single, cohesive, well-structured final response.
Preserve important details. Remove redundancy. Format clearly for the user."""


class PlannerAgent:
    def __init__(self, model: str = "claude-opus-4-5"):
        self.client = anthropic.Anthropic()
        self.model = model

    def create_plan(self, task: str, context: Optional[str] = None) -> dict:
        """Decompose a task into a structured execution plan."""
        user_content = f"Task: {task}"
        if context:
            user_content += f"\n\nAdditional context:\n{context}"

        logger.info(f"Planning task: {task[:80]}...")

        response = self.client.messages.create(
            model=self.model,
            max_tokens=2048,
            system=PLANNER_SYSTEM,
            messages=[{"role": "user", "content": user_content}]
        )

        raw = response.content[0].text.strip()
        if "```" in raw:
            raw = raw.split("```")[1].replace("json", "").strip()

        try:
            plan = json.loads(raw)
            logger.info(f"Plan created: {len(plan.get('tasks', []))} tasks")
            return plan
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse plan JSON: {e}")
            # Fallback: single researcher task
            return {
                "plan_summary": "Direct execution",
                "tasks": [{"task_id": "t1", "agent": "researcher", "instruction": task, "depends_on": []}],
                "synthesis_instruction": "Return the researcher's output directly."
            }

    def synthesize(self, task: str, plan: dict, results: dict) -> str:
        """Synthesize all specialist results into a final cohesive response."""
        results_text = "\n\n".join(
            f"[{task_id.upper()} — {results[task_id].get('agent', '')} agent]\n{results[task_id].get('output', '')}"
            for task_id in results
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=SYNTHESIS_SYSTEM,
            messages=[{
                "role": "user",
                "content": f"""Original task: {task}

Synthesis instruction: {plan.get('synthesis_instruction', 'Combine all results.')}

Specialist outputs:
{results_text}

Produce the final synthesized response:"""
            }]
        )

        return response.content[0].text
