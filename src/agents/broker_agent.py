"""ExchangeBrokerAgent - Central orchestrator for negotiation workflow."""

from typing import Optional

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.agents.base import Agent
from src.agents.resort_agent import ResortAgent
from src.agents.valuation_agent import ValuationAgent
from src.agents.reasoning_agent import ReasoningTraceAgent
from src.models.messages import NegotiationStatus
from src.models.state import NegotiationState, WorkflowOutput
from src.services.llm_service import get_llm_service
from src.config import get_settings
from src.tracing import trace_span, add_span_attributes


class ExchangeBrokerAgent(Agent):
    """Central orchestrator for the negotiation workflow."""

    def __init__(self, llm_enabled: bool = True):
        """Initialize ExchangeBrokerAgent.

        Args:
            llm_enabled: Whether to use LLM features
        """
        super().__init__(name="ExchangeBrokerAgent", llm_enabled=llm_enabled)

        settings = get_settings()
        self.max_rounds = settings.max_negotiation_rounds
        self.max_refine_rounds = settings.max_refine_rounds
        self.convergence_threshold = settings.convergence_threshold

        # Initialize sub-agents
        llm_service = get_llm_service() if llm_enabled else None

        self.resort_agent = ResortAgent(llm_enabled=llm_enabled)
        self.valuation_agent = ValuationAgent(llm_enabled=llm_enabled)
        self.reasoning_agent = ReasoningTraceAgent(llm_enabled=llm_enabled)

        if llm_service:
            self.resort_agent.set_llm_service(llm_service)
            self.valuation_agent.set_llm_service(llm_service)
            self.reasoning_agent.set_llm_service(llm_service)
            
        self.llm_service = llm_service

        # Build workflow graph
        self.workflow = self._build_workflow()

    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow.

        Returns:
            StateGraph workflow
        """
        workflow = StateGraph(NegotiationState)

        # Define nodes
        workflow.add_node("query_rci", self._query_rci_node)
        workflow.add_node("generate_offers", self._generate_offers_node)
        workflow.add_node("evaluate_offers", self._evaluate_offers_node)
        workflow.add_node("router", self._router_node)  # New AI Router
        workflow.add_node("explain_offers", self._explain_offers_node)
        # check_convergence is likely less relevant if router handles "refine" loops,
        # but we keep it for now as a safety check on max rounds or simply to mark end.
        workflow.add_node("check_convergence", self._check_convergence_node)

        # Define edges
        workflow.set_entry_point("query_rci")
        workflow.add_edge("query_rci", "generate_offers")
        workflow.add_edge("generate_offers", "evaluate_offers")
        workflow.add_edge("evaluate_offers", "router") # Evaluate -> Router

        # Conditional routing from router
        workflow.add_conditional_edges(
            "router",
            self._route_next,
            {
                "refine": "generate_offers",
                "finalize": "explain_offers",
                "ask_user": END, # Router wants to stop and ask user
            },
        )
        
        workflow.add_edge("explain_offers", "check_convergence")
        
        # Convergence check loop/end
        workflow.add_conditional_edges(
            "check_convergence",
            self._should_continue,
            {
                "continue": "generate_offers",
                "end": END,
            },
        )

        return workflow

    async def _query_rci_node(self, state: NegotiationState) -> NegotiationState:
        """Query RCI APIs for availability.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        with trace_span(
            "ExchangeBrokerAgent.query_rci_node",
            attributes={
                "negotiation.id": state.negotiation_id,
                "negotiation.round": state.current_round,
            },
        ):
            print(f"DEBUG: Entering query_rci_node. Round {state.current_round}", flush=True)
            state.status = NegotiationStatus.QUERYING_RCI
            # RCI querying happens in ResortAgent
            return state

    async def _generate_offers_node(self, state: NegotiationState) -> NegotiationState:
        """Generate offers using ResortAgent.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        with trace_span(
            "ExchangeBrokerAgent.generate_offers_node",
            attributes={
                "negotiation.id": state.negotiation_id,
                "negotiation.round": state.current_round,
                "negotiation.refine_count": state.refine_count,
                "router.directive": state.router_directive or "initial",
            },
        ):
            print(f"DEBUG: Entering generate_offers_node. Round {state.current_round}", flush=True)
            state.status = NegotiationStatus.GENERATING_OFFERS
            state = await self.resort_agent.process(state)
            
            # Add offer count to span
            add_span_attributes({
                "offers.generated_count": len(state.ranked_offers) if state.ranked_offers else 0,
            })
            
            return state

    async def _evaluate_offers_node(self, state: NegotiationState) -> NegotiationState:
        """Evaluate and rank offers using ValuationAgent.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        with trace_span(
            "ExchangeBrokerAgent.evaluate_offers_node",
            attributes={
                "negotiation.id": state.negotiation_id,
                "negotiation.round": state.current_round,
                "offers.count": len(state.ranked_offers) if state.ranked_offers else 0,
            },
        ):
            print(f"DEBUG: Entering evaluate_offers_node. Round {state.current_round}", flush=True)
            state.status = NegotiationStatus.EVALUATING_OFFERS
            state = await self.valuation_agent.process(state)
            
            # Add evaluation metrics to span
            if state.ranked_offers:
                best_score = state.ranked_offers[0].utility_score.total_score
                add_span_attributes({
                    "offers.best_score": best_score,
                    "offers.evaluated_count": len(state.ranked_offers),
                })
            
            return state

    async def _explain_offers_node(self, state: NegotiationState) -> NegotiationState:
        """Generate explanations using ReasoningTraceAgent.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        with trace_span(
            "ExchangeBrokerAgent.explain_offers_node",
            attributes={
                "negotiation.id": state.negotiation_id,
                "negotiation.round": state.current_round,
            },
        ):
            state = await self.reasoning_agent.process(state)
            state.status = NegotiationStatus.AWAITING_TRAVELER
            return state

    async def _check_convergence_node(self, state: NegotiationState) -> NegotiationState:
        """Check if negotiation has converged.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        # Check if we have offers
        if not state.ranked_offers:
            state.converged = True
            state.status = NegotiationStatus.FAILED
            state.error_message = "No offers available"
            return state

        # Get best score
        best_score = state.ranked_offers[0].utility_score.total_score

        # Check convergence
        if state.previous_best_score is not None:
            delta = abs(best_score - state.previous_best_score)
            state.utility_delta = delta

            if delta < self.convergence_threshold:
                state.converged = True
                state.status = NegotiationStatus.CONFIRMED
        else:
            state.utility_delta = None

        state.previous_best_score = best_score

        # Check max rounds
        state.current_round += 1
        if state.current_round >= state.max_rounds:
            state.converged = True
            state.status = NegotiationStatus.CONFIRMED

        return state

    def _should_continue(self, state: NegotiationState) -> str:
        """Determine if negotiation should continue.

        Args:
            state: Current state

        Returns:
            "continue" or "end"
        """
        if state.converged:
            return "end"

        # Check if traveler submitted counter-offer
        if state.counter_offers and len(state.counter_offers) > state.current_round:
            # Update preferences from counter-offer
            latest_counter = state.counter_offers[-1]
            if latest_counter.adjusted_preferences:
                state.current_preferences = latest_counter.adjusted_preferences
            return "continue"

        # First round always continues to show results
        if state.current_round == 1:
            return "end"

        return "end"

    async def _router_node(self, state: NegotiationState) -> NegotiationState:
        """AI Router node to decide next step based on offer quality.
        
        Args:
            state: Current state
            
        Returns:
            Updated state with router_decision and router_directive
        """
        with trace_span(
            "ExchangeBrokerAgent.router_node",
            attributes={
                "negotiation.id": state.negotiation_id,
                "negotiation.round": state.current_round,
                "negotiation.refine_count": state.refine_count,
                "offers.count": len(state.ranked_offers) if state.ranked_offers else 0,
                "offers.best_score": state.ranked_offers[0].utility_score.total_score if state.ranked_offers else 0,
            },
        ):
            print(f"DEBUG: Entering router_node. Round {state.current_round}, Refine {state.refine_count}, Offers: {len(state.ranked_offers) if state.ranked_offers else 0}", flush=True)
            
            # Check if we've hit max refine rounds
            if state.refine_count >= self.max_refine_rounds:
                print(f"DEBUG: Max refine rounds reached ({state.refine_count}/{self.max_refine_rounds}). Finalizing.", flush=True)
                state.router_decision = "finalize"
                add_span_attributes({"router.decision": "finalize", "router.reason": "max_refine_rounds"})
                return state
            
            # If no offers, we must refine or fail
            if not state.ranked_offers:
                state.router_decision = "refine"
                state.router_directive = "No offers found. Broaden search criteria."
                # SAFETY: Increment both counters to prevent infinite loop
                state.current_round += 1
                state.refine_count += 1
                print(f"DEBUG: [No offers path] Incremented round to {state.current_round}, refine to {state.refine_count}", flush=True)
                add_span_attributes({"router.decision": "refine", "router.reason": "no_offers"})
                return state

            # If we have hit max rounds, force finalize
            if state.current_round >= self.max_rounds:
                 print(f"DEBUG: Max rounds reached ({state.current_round}). Finalizing.", flush=True)
                 state.router_decision = "finalize"
                 # No need to increment - we're at max already
                 add_span_attributes({"router.decision": "finalize", "router.reason": "max_rounds"})
                 return state

            # LLM Logic
            if self.llm_service:
                # Prepare summary for LLM
                top_offer = state.ranked_offers[0]
                scores = top_offer.utility_score.component_scores
                total_score = top_offer.utility_score.total_score
                
                prompt = f"""You are the Negotiation Orchestrator. Analyze the current best offer and decide the next step.
                
                Current Best Offer Score: {total_score}/100
                Component Scores: {scores}
                Request: {state.current_preferences.raw_request or state.current_preferences}
                Round: {state.current_round + 1}
                
                DECISION RULES:
                1. SCORES TOO LOW (< 70):
                   - Decision: "refine"
                   - Directive: Suggest specific strategy shift (e.g., "Try flexible dates", "Look for 2BR instead", "Search nearby resorts").
                
                2. AMBIGUOUS REQUEST (If scores are low AND request was vague, e.g. just "vacation"):
                   - Decision: "ask_user"
                   - Directive: Question to ask user.
                   
                3. GOOD SCORES (> 70):
                   - Decision: "finalize"
                   - Directive: "Proceed to explanation"
                
                OUTPUT FORMAT:
                Decision: [refine|ask_user|finalize]
                Directive: [Brief instruction]
                """
                
                try:
                    response = await self.llm_service.generate(prompt, temperature=0.2)
                    lines = response.strip().split('\n')
                    decision = "finalize"
                    directive = ""
                    
                    for line in lines:
                        if line.lower().startswith("decision:"):
                            decision = line.split(":", 1)[1].strip().lower()
                        if line.lower().startswith("directive:"):
                            directive = line.split(":", 1)[1].strip()
                            
                    # Validate decision
                    if decision not in ["refine", "ask_user", "finalize"]:
                        decision = "finalize"
                        
                    state.router_decision = decision
                    state.router_directive = directive
                    
                    # Add router decision to span
                    add_span_attributes({
                        "router.decision": decision,
                        "router.directive": directive,
                        "router.method": "llm",
                    })
                    
                    # Create trace
                    trace = self.create_reasoning_trace(
                        negotiation_id=state.negotiation_id,
                        decision_point="Router Decision",
                        inputs={"score": total_score, "round": state.current_round},
                        reasoning=f"Router chose {decision}: {directive}",
                        outputs={"decision": decision}
                    )
                    state.reasoning_traces.append(trace)
                    
                    # SAFETY: Increment round on "refine" to prevent infinite recursion loops
                    if state.router_decision == "refine":
                        state.current_round += 1
                        state.refine_count += 1
                        print(f"DEBUG: [LLM path] Incremented round to {state.current_round}, refine to {state.refine_count}", flush=True)
                    
                    return state
                    
                except Exception as e:
                    print(f"Router LLM failed: {e}")
                    
            # Fallback Logic
            best_score = state.ranked_offers[0].utility_score.total_score if state.ranked_offers else 0
            print(f"DEBUG: Router check - Round: {state.current_round}, Best Score: {best_score}")
            
            if best_score < 70 and state.current_round < self.max_rounds:
                state.router_decision = "refine"
                state.router_directive = "Score too low, trying standard substitutions."
            else:
                state.router_decision = "finalize"
                state.router_directive = "Proceeding with best available."
            
            # Add router decision to span
            add_span_attributes({
                "router.decision": state.router_decision,
                "router.directive": state.router_directive,
                "router.method": "fallback",
            })
                
            # SAFETY: Increment round on "refine" to prevents infinite recursion loops
            # This counts the refinement attempt as a negotiation round.
            if state.router_decision == "refine":
                state.current_round += 1
                state.refine_count += 1
                print(f"DEBUG: [Fallback path] Incremented round to {state.current_round}, refine to {state.refine_count}", flush=True)
                
            return state

    def _route_next(self, state: NegotiationState) -> str:
        """Determine next node based on router decision."""
        decision = state.router_decision or "finalize"
        print(f"DEBUG: _route_next returning: {decision}", flush=True)
        return decision


    async def validate(self, state: NegotiationState) -> bool:
        """Validate state for processing.

        Args:
            state: Current state

        Returns:
            True if valid
        """
        return state.current_preferences is not None

    async def process(self, state: NegotiationState) -> NegotiationState:
        """Process negotiation workflow.

        Args:
            state: Initial state

        Returns:
            Final state
        """
        # Compile workflow without checkpointer for simplicity
        app = self.workflow.compile()

        # Run workflow
        result = await app.ainvoke(state, {"recursion_limit": 25})

        # LangGraph returns a dict, convert back to NegotiationState
        if isinstance(result, dict):
            return NegotiationState(**result)
        return result

    async def start_negotiation(
        self, state: NegotiationState
    ) -> WorkflowOutput:
        """Start a new negotiation.

        Args:
            state: Initial negotiation state

        Returns:
            Workflow output
        """
        with trace_span(
            "ExchangeBrokerAgent.start_negotiation",
            attributes={
                "negotiation.id": state.negotiation_id,
                "negotiation.max_rounds": state.max_rounds,
                "request.raw": state.current_preferences.raw_request if state.current_preferences else "",
            },
        ):
            # Process workflow
            final_state = await self.process(state)
            
            # Add final metrics to span
            add_span_attributes({
                "negotiation.final_round": final_state.current_round,
                "negotiation.converged": final_state.converged,
                "negotiation.status": final_state.status.value if final_state.status else "unknown",
                "offers.final_count": len(final_state.ranked_offers) if final_state.ranked_offers else 0,
            })

            return WorkflowOutput(
                negotiation_id=final_state.negotiation_id,
                status=final_state.status,
                ranked_offers=final_state.ranked_offers,
                explanation=final_state.current_explanation,
                converged=final_state.converged,
                error=final_state.error_message,
                metadata=final_state.metadata,
            )

    async def handle_counter_offer(
        self, state: NegotiationState
    ) -> WorkflowOutput:
        """Handle a counter-offer and continue negotiation.

        Args:
            state: State with counter-offer

        Returns:
            Workflow output
        """
        # Process another round
        final_state = await self.process(state)

        return WorkflowOutput(
            negotiation_id=final_state.negotiation_id,
            status=final_state.status,
            ranked_offers=final_state.ranked_offers,
            explanation=final_state.current_explanation,
            converged=final_state.converged,
            error=final_state.error_message,
            metadata=final_state.metadata,
        )
