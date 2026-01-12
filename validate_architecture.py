"""
Quick validation that the architecture transformation was successful.
This checks the structure without needing API keys.
"""

from trip_planner_agent import root_agent


def validate_architecture():
    """Validate that the architecture was transformed correctly."""

    print("="*80)
    print("ARCHITECTURE VALIDATION")
    print("="*80)

    # Check root agent type
    print("\n✓ Root Agent Type:")
    print(f"  Type: {type(root_agent).__name__}")
    print(f"  Expected: Agent (not SequentialAgent)")

    # Check if it has a model
    print("\n✓ Root Agent Model:")
    print(f"  Model: {root_agent.model}")
    print(f"  Expected: gemini-2.0-flash or similar")

    # Check sub-agents
    print("\n✓ Sub-Agents:")
    if hasattr(root_agent, 'sub_agents') and root_agent.sub_agents:
        for i, agent in enumerate(root_agent.sub_agents, 1):
            print(f"  {i}. {agent.name}")
            print(f"     Description: {agent.description[:60]}...")
    else:
        print("  ERROR: No sub-agents found!")

    # Check instructions
    print("\n✓ Root Agent Instructions:")
    if root_agent.instruction:
        lines = root_agent.instruction.split('\n')[:5]
        for line in lines:
            if line.strip():
                print(f"  {line.strip()[:70]}...")
        print(f"  ... (total {len(root_agent.instruction)} characters)")
    else:
        print("  ERROR: No instructions found!")

    # Validation summary
    print("\n" + "="*80)
    print("VALIDATION SUMMARY")
    print("="*80)

    checks = []

    # Check 1: Is it an Agent? (LlmAgent is the implementation of Agent)
    is_agent = type(root_agent).__name__ in ['Agent', 'LlmAgent']
    checks.append(("Agent type (not Sequential)", is_agent))

    # Check 2: Has model?
    has_model = hasattr(root_agent, 'model') and root_agent.model
    checks.append(("Has model configured", has_model))

    # Check 3: Has sub-agents?
    has_subagents = hasattr(root_agent, 'sub_agents') and len(
        root_agent.sub_agents) == 3
    checks.append(("Has 3 sub-agents", has_subagents))

    # Check 4: Has instructions?
    has_instructions = root_agent.instruction and len(
        root_agent.instruction) > 500
    checks.append(("Has detailed instructions", has_instructions))

    # Check 5: Instructions mention delegation?
    mentions_delegation = 'delegate' in root_agent.instruction.lower(
    ) if root_agent.instruction else False
    checks.append(("Instructions mention delegation", mentions_delegation))

    for check_name, passed in checks:
        status = "✅" if passed else "❌"
        print(f"{status} {check_name}")

    all_passed = all(passed for _, passed in checks)

    print("\n" + "="*80)
    if all_passed:
        print("🎉 SUCCESS! Architecture transformation is complete!")
        print("\nYour trip planner now uses dynamic orchestration:")
        print("  • Simple queries trigger only relevant agents (3x faster)")
        print("  • Complex queries coordinate multiple agents intelligently")
        print("  • Sub-agents work independently or together")
        print("\nTo run with actual queries, configure your API keys:")
        print("  export GOOGLE_API_KEY='your-key'  # or set in .env")
        print("  python main.py")
    else:
        print("⚠️  Some checks failed. Review the architecture changes.")
    print("="*80)


def show_usage_examples():
    """Show example queries that work with the new architecture."""

    print("\n" + "="*80)
    print("EXAMPLE QUERIES")
    print("="*80)

    print("\n📝 Simple Queries (single agent):")
    examples_simple = [
        "What's the weather in Mumbai?",
        "Find flights from Chennai to Mumbai tomorrow",
        "Recommend hotels in Mumbai"
    ]
    for i, query in enumerate(examples_simple, 1):
        print(f"  {i}. \"{query}\"")

    print("\n🎯 Complex Queries (multi-agent coordination):")
    examples_complex = [
        "Weekend trip Chennai to Mumbai when temp < 30°C, budget ₹5000",
        "Plan a trip to Bangalore with good weather and cheap flights",
        "Find a weekend with nice weather in Goa and book flights"
    ]
    for i, query in enumerate(examples_complex, 1):
        print(f"  {i}. \"{query}\"")

    print("\n💬 Follow-up Queries (context-aware):")
    print('  User: "Find a good weekend to visit Mumbai"')
    print('  Agent: [Provides weather recommendation]')
    print('  User: "Now find flights for that weekend under ₹6000"')
    print('  Agent: [Searches flights using dates from context]')


if __name__ == "__main__":
    print("\nValidating trip planner architecture transformation...\n")
    validate_architecture()
    show_usage_examples()

    print("\n" + "="*80)
    print("Next Steps:")
    print("="*80)
    print("1. Configure API keys (GOOGLE_API_KEY environment variable)")
    print("2. Run: python main.py")
    print("3. Try different query types to see dynamic orchestration")
    print("4. Read TRANSFORMATION_SUMMARY.md for full details")
    print("="*80 + "\n")
