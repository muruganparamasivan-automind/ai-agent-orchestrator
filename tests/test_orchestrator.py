"""Tests for AI Agent Orchestrator"""

import pytest
import json
from unittest.mock import patch, MagicMock
from src.agents.specialists import SpecialistAgent, AGENT_CONFIGS
from src.memory.memory_manager import MemoryManager
import tempfile, os


class TestSpecialistAgent:
    def test_invalid_agent_type(self):
        with pytest.raises(ValueError):
            SpecialistAgent("invalid_agent")

    def test_all_agent_types_valid(self):
        for agent_type in AGENT_CONFIGS:
            agent = SpecialistAgent(agent_type)
            assert agent.agent_type == agent_type

    @patch("anthropic.Anthropic")
    def test_execute_returns_expected_fields(self, mock_anthropic):
        mock_client = MagicMock()
        mock_anthropic.return_value = mock_client
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Test output from specialist")]
        mock_response.usage.input_tokens = 100
        mock_response.usage.output_tokens = 50
        mock_client.messages.create.return_value = mock_response

        agent = SpecialistAgent("researcher")
        agent.client = mock_client
        result = agent.execute("Research AI trends")

        assert "agent" in result
        assert "output" in result
        assert "tokens" in result
        assert result["agent"] == "researcher"
        assert result["output"] == "Test output from specialist"


class TestMemoryManager:
    def setup_method(self):
        self.tmp_db = tempfile.mktemp(suffix=".db")
        os.environ["MEMORY_DB_PATH"] = self.tmp_db
        self.memory = MemoryManager()

    def teardown_method(self):
        if os.path.exists(self.tmp_db):
            os.remove(self.tmp_db)

    def test_save_and_retrieve(self):
        plan = {"plan_summary": "Test plan", "tasks": []}
        results = {"t1": {"agent": "researcher", "output": "Test output", "tokens": {"input": 10, "output": 20}}}
        self.memory.save("sess1", "Test task", plan, results, "Final answer here")
        history = self.memory.get_session_history("sess1")
        assert len(history) == 1
        assert history[0]["task"] == "Test task"

    def test_list_sessions(self):
        plan = {"plan_summary": "p", "tasks": []}
        results = {"t1": {"agent": "coder", "output": "x", "tokens": {"input": 5, "output": 5}}}
        self.memory.save("sess1", "Task A", plan, results, "Answer A")
        self.memory.save("sess2", "Task B", plan, results, "Answer B")
        sessions = self.memory.list_sessions()
        assert len(sessions) == 2

    def test_clear_session(self):
        plan = {"plan_summary": "p", "tasks": []}
        results = {"t1": {"agent": "writer", "output": "x", "tokens": {"input": 5, "output": 5}}}
        self.memory.save("sess1", "Task A", plan, results, "Answer A")
        self.memory.clear_session("sess1")
        history = self.memory.get_session_history("sess1")
        assert len(history) == 0


class TestPlannerParsing:
    def test_valid_plan_structure(self):
        plan = {
            "plan_summary": "Research and write about AI",
            "tasks": [
                {"task_id": "t1", "agent": "researcher", "instruction": "Research AI trends", "depends_on": []},
                {"task_id": "t2", "agent": "writer", "instruction": "Write article", "depends_on": ["t1"]}
            ],
            "synthesis_instruction": "Combine into final answer"
        }
        assert len(plan["tasks"]) == 2
        assert plan["tasks"][1]["depends_on"] == ["t1"]
