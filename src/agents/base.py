"""Base agent interface and abstract classes."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from src.models.messages import ReasoningTrace
from src.models.state import NegotiationState


class Agent(ABC):
    """Base agent interface."""

    def __init__(self, name: str, llm_enabled: bool = True):
        """Initialize agent.

        Args:
            name: Agent name
            llm_enabled: Whether LLM features are enabled
        """
        self.name = name
        self.llm_enabled = llm_enabled

    @abstractmethod
    async def process(self, state: NegotiationState) -> NegotiationState:
        """Process the current state and return updated state.

        Args:
            state: Current negotiation state

        Returns:
            Updated negotiation state
        """
        pass

    @abstractmethod
    async def validate(self, state: NegotiationState) -> bool:
        """Validate if the agent can process the current state.

        Args:
            state: Current negotiation state

        Returns:
            True if state is valid for processing
        """
        pass

    def create_reasoning_trace(
        self,
        negotiation_id: str,
        decision_point: str,
        inputs: Dict[str, Any],
        reasoning: str,
        outputs: Dict[str, Any],
    ) -> ReasoningTrace:
        """Create a reasoning trace for audit and learning.

        Args:
            negotiation_id: Negotiation ID
            decision_point: Description of decision point
            inputs: Input data
            reasoning: Reasoning explanation
            outputs: Output data

        Returns:
            ReasoningTrace object
        """
        import uuid
        from datetime import datetime

        return ReasoningTrace(
            trace_id=str(uuid.uuid4()),
            negotiation_id=negotiation_id,
            timestamp=datetime.utcnow(),
            agent_name=self.name,
            decision_point=decision_point,
            inputs=inputs,
            reasoning=reasoning,
            outputs=outputs,
            llm_used=self.llm_enabled,
        )


class LLMAgent(Agent):
    """Base class for agents that use LLM capabilities."""

    def __init__(self, name: str, llm_enabled: bool = True):
        """Initialize LLM agent.

        Args:
            name: Agent name
            llm_enabled: Whether LLM features are enabled
        """
        super().__init__(name, llm_enabled)
        self.llm_service: Optional[Any] = None

    def set_llm_service(self, llm_service: Any) -> None:
        """Set the LLM service for this agent.

        Args:
            llm_service: LLM service instance
        """
        self.llm_service = llm_service

    async def llm_call(
        self, prompt: str, temperature: Optional[float] = None
    ) -> Optional[str]:
        """Make an LLM call with fallback handling.

        Args:
            prompt: Prompt to send to LLM
            temperature: Temperature for generation

        Returns:
            LLM response or None if LLM disabled/failed
        """
        if not self.llm_enabled or not self.llm_service:
            return None

        try:
            return await self.llm_service.generate(prompt, temperature=temperature)
        except Exception as e:
            # Log error and return None to trigger fallback
            print(f"LLM call failed in {self.name}: {e}")
            return None

    @abstractmethod
    async def process_with_llm(self, state: NegotiationState) -> NegotiationState:
        """Process state using LLM capabilities.

        Args:
            state: Current negotiation state

        Returns:
            Updated negotiation state
        """
        pass

    @abstractmethod
    async def process_without_llm(self, state: NegotiationState) -> NegotiationState:
        """Process state using rule-based fallback.

        Args:
            state: Current negotiation state

        Returns:
            Updated negotiation state
        """
        pass

    async def process(self, state: NegotiationState) -> NegotiationState:
        """Process state with LLM or fallback to rule-based.

        Args:
            state: Current negotiation state

        Returns:
            Updated negotiation state
        """
        if self.llm_enabled and self.llm_service:
            try:
                return await self.process_with_llm(state)
            except Exception as e:
                print(f"LLM processing failed in {self.name}, falling back: {e}")
                return await self.process_without_llm(state)
        else:
            return await self.process_without_llm(state)
