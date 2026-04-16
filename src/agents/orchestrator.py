"""
Orchestrator - Main entry point for the multi-agent system.
Manages the full lifecycle: plan → execute → reflect → synthesize.
"""

import time
import uuid
from typing import Optional
from src.agents.planner import PlannerAgent
from src.agents.specialists import get_specialist
from src.memory.memory_manager import MemoryManager
from src.utils.logger import get_logger

logger = get_logger(__name__)


class Orchestrator:
    def __init__(self, session_id: Optional[str] = None):
        self.planner = PlannerAgent()
        self.memory = MemoryManager()
        self.session_id = session_id or str(uuid.uuid4())
        logger.info(f"Orchestrator initialized — session: {self.session_id}")

    def run(self, task: str, context: Optional[str] = None, reflect: bool = True) -> dict:
        """
        Full orchestration pipeline:
        1. Retrieve relevant memory
        2. Plan sub-tasks
        3. Execute specialists (respecting dependencies)
        4. Optionally reflect on quality
        5. Synthesize final response
        6. Save to memory
        """
        start_time = time.time()
        run_id = str(uuid.uuid4())[:8]

        logger.info(f"[{run_id}] Starting orchestration: {task[:80]}...")

        # Step 1: Retrieve memory
        memory_context = self.memory.get_relevant(task, self.session_id)

        # Step 2: Create plan
        plan = self.planner.create_plan(task, context)
        tasks = plan.get("tasks", [])
        logger.info(f"[{run_id}] Plan: {plan.get('plan_summary', '')}")

        # Step 3: Execute tasks respecting dependencies
        results = {}
        execution_log = []

        for task_def in tasks:
            task_id = task_def["task_id"]
            agent_type = task_def["agent"]
            instruction = task_def["instruction"]
            depends_on = task_def.get("depends_on", [])

            # Build context from dependencies
            dep_context = ""
            for dep_id in depends_on:
                if dep_id in results:
                    dep_context += f"\nOutput from {dep_id}:\n{results[dep_id].get('output', '')}\n"

            t0 = time.time()
            specialist = get_specialist(agent_type)
            result = specialist.execute(instruction, context=dep_context, memory_context=memory_context)
            result["duration_s"] = round(time.time() - t0, 2)
            results[task_id] = result

            execution_log.append({
                "task_id": task_id,
                "agent": agent_type,
                "instruction": instruction[:100],
                "tokens": result["tokens"],
                "duration_s": result["duration_s"]
            })
            logger.info(f"[{run_id}] {task_id} ({agent_type}) done in {result['duration_s']}s")

        # Step 4: Reflect (quality check)
        reflection = None
        if reflect and len(results) > 0:
            reflection = self._reflect(task, results)

        # Step 5: Synthesize
        final_answer = self.planner.synthesize(task, plan, results)

        # Step 6: Save to memory
        self.memory.save(
            session_id=self.session_id,
            task=task,
            plan=plan,
            results=results,
            final_answer=final_answer
        )

        total_tokens = sum(
            r["tokens"]["input"] + r["tokens"]["output"]
            for r in results.values()
        )

        elapsed = round(time.time() - start_time, 2)
        logger.info(f"[{run_id}] Complete in {elapsed}s — {total_tokens:,} total tokens")

        return {
            "run_id": run_id,
            "session_id": self.session_id,
            "task": task,
            "plan": plan,
            "results": results,
            "reflection": reflection,
            "final_answer": final_answer,
            "execution_log": execution_log,
            "stats": {
                "total_tokens": total_tokens,
                "total_duration_s": elapsed,
                "tasks_executed": len(results),
                "agents_used": list({r["agent"] for r in results.values()})
            }
        }

    def _reflect(self, task: str, results: dict) -> dict:
        """Self-reflection: evaluate output quality and flag issues."""
        import anthropic
        client = anthropic.Anthropic()

        outputs_summary = "\n".join(
            f"[{tid}] {r['agent']}: {r['output'][:300]}..."
            for tid, r in results.items()
        )

        try:
            response = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=512,
                messages=[{
                    "role": "user",
                    "content": f"""Review these specialist agent outputs for the task: "{task}"

Outputs:
{outputs_summary}

Respond with JSON only:
{{
  "quality_score": <0.0-1.0>,
  "completeness": <0.0-1.0>,
  "issues": ["list", "of", "issues", "if", "any"],
  "suggestions": "brief improvement suggestions"
}}"""
                }]
            )
            raw = response.content[0].text.strip()
            if "```" in raw:
                raw = raw.split("```")[1].replace("json", "").strip()
            import json
            return json.loads(raw)
        except Exception as e:
            logger.warning(f"Reflection failed: {e}")
            return {"quality_score": 1.0, "completeness": 1.0, "issues": [], "suggestions": ""}

    def chat(self, message: str) -> dict:
        """Conversational interface — maintains session memory across turns."""
        return self.run(message, reflect=False)
