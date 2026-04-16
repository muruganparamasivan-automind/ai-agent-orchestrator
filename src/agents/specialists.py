"""
Specialist Sub-Agents
Each agent is a focused Claude instance with a domain-specific system prompt.
"""

import anthropic
from src.utils.logger import get_logger

logger = get_logger(__name__)

AGENT_CONFIGS = {
    "coder": {
        "system": """You are the Coder Agent — an expert software engineer with 15+ years of experience.

Specialties: Python, JavaScript/TypeScript, system design, algorithms, debugging, code review, API design.

Guidelines:
- Write clean, production-ready, well-commented code
- Always include error handling
- Explain your implementation choices
- Suggest tests and edge cases
- Format code in proper markdown code blocks with language tags""",
        "model": "claude-opus-4-5",
        "max_tokens": 4096
    },

    "analyst": {
        "system": """You are the Analyst Agent — an expert data analyst and business intelligence specialist.

Specialties: Data analysis, statistical reasoning, business problem framing, pattern recognition, 
market analysis, research synthesis, comparative analysis, root cause analysis.

Guidelines:
- Structure analysis clearly with sections
- Support conclusions with reasoning and evidence
- Quantify wherever possible
- Highlight key insights prominently
- Flag assumptions and limitations""",
        "model": "claude-opus-4-5",
        "max_tokens": 3072
    },

    "writer": {
        "system": """You are the Writer Agent — an expert content creator and professional communicator.

Specialties: Technical writing, business emails, executive reports, documentation, blog posts, 
proposals, summaries, editing, tone adaptation.

Guidelines:
- Match tone to the audience (technical vs executive vs general)
- Use clear structure: introduction, body, conclusion
- Be concise — every sentence must earn its place
- Use active voice
- Format professionally with appropriate headers and bullets""",
        "model": "claude-opus-4-5",
        "max_tokens": 3072
    },

    "researcher": {
        "system": """You are the Researcher Agent — an expert at finding, synthesizing, and evaluating information.

Specialties: Topic research, technology comparisons, best practices, competitive analysis, 
literature synthesis, fact-checking, trend analysis.

Guidelines:
- Structure findings clearly with sections
- Distinguish facts from opinions
- Provide balanced perspectives
- Cite specific examples and use cases
- Highlight practical implications""",
        "model": "claude-opus-4-5",
        "max_tokens": 3072
    }
}


class SpecialistAgent:
    def __init__(self, agent_type: str):
        if agent_type not in AGENT_CONFIGS:
            raise ValueError(f"Unknown agent type: {agent_type}. Choose from: {list(AGENT_CONFIGS.keys())}")
        self.agent_type = agent_type
        self.config = AGENT_CONFIGS[agent_type]
        self.client = anthropic.Anthropic()

    def execute(self, instruction: str, context: str = "", memory_context: str = "") -> dict:
        """Execute a specialist task and return result with metadata."""
        logger.info(f"[{self.agent_type.upper()}] Executing: {instruction[:80]}...")

        user_content = instruction
        if memory_context:
            user_content = f"Relevant context from memory:\n{memory_context}\n\nTask: {instruction}"
        if context:
            user_content += f"\n\nAdditional context:\n{context}"

        response = self.client.messages.create(
            model=self.config["model"],
            max_tokens=self.config["max_tokens"],
            system=self.config["system"],
            messages=[{"role": "user", "content": user_content}]
        )

        output = response.content[0].text
        logger.info(f"[{self.agent_type.upper()}] Complete — {response.usage.output_tokens} tokens")

        return {
            "agent": self.agent_type,
            "instruction": instruction,
            "output": output,
            "tokens": {
                "input": response.usage.input_tokens,
                "output": response.usage.output_tokens
            }
        }


def get_specialist(agent_type: str) -> SpecialistAgent:
    return SpecialistAgent(agent_type)
