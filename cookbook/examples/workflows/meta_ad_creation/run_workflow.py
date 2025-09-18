"""Meta Ads Campaign Workflow built with Agno.

This workflow implements a creative-direction pipeline that:
- Turns a campaign brief and targeted audience segments into three Meta ad variations per segment.
- Enforces tight copy rules (unique concepts, 3-6 word headlines, 1-2 line body, strong CTA, no en-dash characters).
- Injects a human-in-the-loop confirmation gate before each set of AI image prompts is generated.
- Produces ready-to-use copy blocks paired with visual prompts for 1:1 feed, 9:16 stories/reels, and 1.91:1 wide placements.

Run `pip install agno openai` (and configure `OPENAI_API_KEY`) before executing this script.
"""

from __future__ import annotations

import textwrap
from typing import List

from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.tools import tool
from agno.workflow import Step, Workflow
from agno.workflow.types import StepInput, StepOutput
from pydantic import BaseModel, Field, validator


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


class AudienceSegment(BaseModel):
    """Target audience specification for the campaign."""

    label: str = Field(description="Friendly name for the audience segment.")
    description: str = Field(
        description="Snapshot of the audience's lifestyle or context (1-2 sentences)."
    )
    primary_goal: str = Field(
        description="Desired outcome the audience wants to achieve related to the product."
    )
    pain_point: str = Field(
        description="Core frustration or barrier this audience feels today."
    )
    motivation: str = Field(
        description="Emotional trigger or motivation we should tap into."
    )


class CampaignBrief(BaseModel):
    """Overall product/brand brief supplied to the workflow."""

    product_name: str
    product_description: str
    key_benefits: List[str]
    proof_points: List[str]
    packaging_details: str
    brand_voice: str
    brand_palette: List[str] = Field(
        default_factory=lambda: ["teal", "orange"],
        description="Brand color accents to reinforce inside prompts.",
    )
    segments: List[AudienceSegment]

    @validator("key_benefits", "proof_points", "segments")
    def non_empty_list(cls, value: List):  # type: ignore[override]
        if not value:
            msg = "A non-empty list is required."
            raise ValueError(msg)
        return value


class AdVariation(BaseModel):
    name: str = Field(description="Identifier for the ad variation (e.g., 'Ad Variation 1').")
    headline: str = Field(description="3-6 word primary headline.")
    body: str = Field(description="Compelling 1-2 line body copy.")
    cta: str = Field(description="Bold, action-oriented CTA.")
    concept_summary: str = Field(
        description="One sentence explanation of the creative idea and emotional hook."
    )


class AudienceAdSet(BaseModel):
    audience: str
    variations: List[AdVariation]

    @validator("variations")
    def exactly_three_variations(cls, value: List[AdVariation]):  # type: ignore[override]
        if len(value) != 3:
            raise ValueError("Each audience must return exactly 3 ad variations.")
        return value


class VisualPromptSet(BaseModel):
    feed_1x1: str = Field(description="Prompt for 1:1 Meta feed placement.")
    story_9x16: str = Field(description="Prompt for 9:16 Stories/Reels placement.")
    wide_1_91x1: str = Field(description="Prompt for 1.91:1 horizontal placement.")


class AudienceDelivery(BaseModel):
    audience: str
    ads: List[AdVariation]
    visuals: List[VisualPromptSet]


class CampaignDelivery(BaseModel):
    """Top-level structure returned in the workflow payload."""

    product_name: str
    brand_palette: List[str]
    segments: List[AudienceDelivery]


# ---------------------------------------------------------------------------
# Agents & Tools
# ---------------------------------------------------------------------------


COPYWRITER_INSTRUCTIONS = [
    "You are an elite Meta Ads creative director crafting campaigns with scroll-stopping clarity.",
    "Produce three distinct ad variations per audience segment.",
    "Headlines must be 3-6 words, bold, and benefit-driven.",
    "Body copy must be exactly 1-2 short sentences. Keep them energetic and easy to scan.",
    "Each CTA must be unique, direct, and command action (e.g., 'Reset your day', 'Try AquaFlow').",
    "Every variation needs a unique concept or storyline. Repetition of angles is not allowed.",
    "Avoid using en dash (–) or em dash (—) characters anywhere in the copy.",
    "Do not reuse CTAs, headlines, or concepts across the three variations for a segment.",
    "Focus each variation on a specific emotional hook born from the audience insights.",
    "Return copy that is persuasive, vivid, and crafted for paid social performance.",
]


copywriter_agent = Agent(
    name="Meta Campaign Copywriter",
    model=OpenAIChat(id="gpt-4o"),
    instructions=COPYWRITER_INSTRUCTIONS,
    output_schema=AudienceAdSet,
    markdown=False,
)


@tool(name="confirm_visual_generation", requires_confirmation=True)
def confirm_visual_generation(audience: str, variation_name: str, headline: str) -> str:
    """Pause the workflow until the user approves generating visuals for the provided ad copy."""

    return (
        f"Approved visual generation for {audience} - {variation_name} with headline '{headline}'."
    )


CONFIRMATION_AGENT_INSTRUCTIONS = [
    "You coordinate visual prompt creation.",
    "Before any visual is generated you MUST call the confirm_visual_generation tool with the audience, variation name, and headline.",
    "Do not attempt to fabricate approval; always wait until confirmation is granted.",
    "After confirmation, acknowledge that the team can proceed with prompt generation.",
]


confirmation_agent = Agent(
    name="Visual Approval Coordinator",
    model=OpenAIChat(id="gpt-4o-mini"),
    instructions=CONFIRMATION_AGENT_INSTRUCTIONS,
    tools=[confirm_visual_generation],
    markdown=False,
)


VISUAL_DIRECTOR_INSTRUCTIONS = [
    "You translate approved ad copy into cinematic AI image prompts for Meta placements.",
    "Ensure each prompt mirrors the exact concept in the copy and highlights the product packaging described.",
    "Always include teal and orange accents unless a different palette override is supplied.",
    "Keep prompts vibrant, professional, and tailored to the specified aspect ratio.",
    "Each prompt must describe the scene, subject, emotion, environment, and brand styling.",
    "Do not repeat the same visual setup between prompts—each format should feel native to its placement.",
]


visual_director_agent = Agent(
    name="Meta Visual Director",
    model=OpenAIChat(id="gpt-4o"),
    instructions=VISUAL_DIRECTOR_INSTRUCTIONS,
    output_schema=VisualPromptSet,
    markdown=False,
)


# ---------------------------------------------------------------------------
# Workflow step implementation
# ---------------------------------------------------------------------------


def build_campaign_assets(step_input: StepInput) -> StepOutput:
    """Generate ad copy and human-confirmed visual prompts per audience segment."""

    brief: CampaignBrief = step_input.input
    deliveries: List[AudienceDelivery] = []
    rendered_blocks: List[str] = []

    for segment in brief.segments:
        # 1. Generate three ad variations for the segment.
        copy_prompt = textwrap.dedent(
            f"""
            Prepare a Meta ads trio for the audience segment "{segment.label}".

            Product: {brief.product_name}
            Description: {brief.product_description}
            Key benefits: {', '.join(brief.key_benefits)}
            Proof points: {', '.join(brief.proof_points)}
            Packaging details: {brief.packaging_details}
            Brand voice: {brief.brand_voice}
            Audience snapshot: {segment.description}
            Audience goal: {segment.primary_goal}
            Audience pain point: {segment.pain_point}
            Motivation to emphasize: {segment.motivation}

            Output Requirements:
            - Three variations, each with fields defined in the schema.
            - Headlines must be 3-6 words and use no dash characters.
            - Bodies must be one or two concise sentences.
            - CTAs must be unique, punchy, and action-oriented.
            - Each concept must feel entirely different in positioning, story, and emotional hook.
            - Make copy high-energy, modern, and crafted for paid social.
            """
        ).strip()

        copy_response = copywriter_agent.run(copy_prompt)
        ad_set: AudienceAdSet = copy_response.content

        segment_visuals: List[VisualPromptSet] = []
        segment_block: List[str] = []

        for idx, variation in enumerate(ad_set.variations, start=1):
            # 2. Force confirmation before visuals.
            confirmation_message = textwrap.dedent(
                f"""
                The team is ready to create visuals for {segment.label} — {variation.name}.
                Headline: {variation.headline}
                Concept summary: {variation.concept_summary}
                CTA: {variation.cta}
                """
            ).strip()

            confirmation_response = confirmation_agent.run(confirmation_message)
            if confirmation_response.is_paused and confirmation_response.tools:
                for tool_call in confirmation_response.tools:  # type: ignore[assignment]
                    user_choice = input(
                        f"Approve visuals for {segment.label} — {variation.name} (y/n)? ".strip()
                    ).lower()
                    if user_choice != "y":
                        confirmation_agent.cancel_run(run_response=confirmation_response)
                        raise RuntimeError(
                            f"Visual generation declined for {segment.label} — {variation.name}."
                        )
                    tool_call.confirmed = True

                confirmation_response = confirmation_agent.continue_run(
                    run_response=confirmation_response
                )

            # 3. Generate placement-specific prompts post-approval.
            palette = ", ".join(brief.brand_palette)
            visual_prompt = textwrap.dedent(
                f"""
                Product: {brief.product_name}
                Packaging: {brief.packaging_details}
                Brand palette accents: {palette}
                Audience: {segment.label}
                Copy headline: {variation.headline}
                Copy body: {variation.body}
                CTA: {variation.cta}
                Concept summary: {variation.concept_summary}

                Generate cinematic prompts for 1:1 feed, 9:16 stories/reels, and 1.91:1 wide placements.
                Each prompt must reference the product packaging and stay faithful to the concept.
                Keep visuals clean, professional, high-contrast, and scroll-stopping.
                """
            ).strip()

            visual_response = visual_director_agent.run(visual_prompt)
            visual_set: VisualPromptSet = visual_response.content
            segment_visuals.append(visual_set)

            # 4. Render text block for this ad variation.
            ads_header = f"{segment.label} — Ad {idx}"
            ad_copy = (
                f"Headline: {variation.headline}\n"
                f"Body: {variation.body}\n"
                f"CTA: {variation.cta}\n"
                f"Concept: {variation.concept_summary}"
            )
            prompts_block = (
                "AI Prompts:\n"
                f"  • Feed 1:1 → {visual_set.feed_1x1}\n"
                f"  • Stories/Reels 9:16 → {visual_set.story_9x16}\n"
                f"  • Wide 1.91:1 → {visual_set.wide_1_91x1}"
            )
            segment_block.append(f"{ads_header}\n{ad_copy}\n{prompts_block}")

        deliveries.append(
            AudienceDelivery(audience=segment.label, ads=ad_set.variations, visuals=segment_visuals)
        )
        rendered_blocks.append("\n\n".join(segment_block))

    rendered_output = "\n\n".join(rendered_blocks)

    return StepOutput(
        content=rendered_output,
        data=CampaignDelivery(
            product_name=brief.product_name,
            brand_palette=brief.brand_palette,
            segments=deliveries,
        ).model_dump(),
        success=True,
    )


meta_ads_workflow = Workflow(
    name="Meta Ads Campaign Workflow",
    description="Creates Meta ad copy and confirms visuals per audience segment.",
    steps=[
        Step(
            name="Campaign Builder",
            executor=build_campaign_assets,
            description="Generate copy and visual prompts for each audience segment.",
        )
    ],
)


if __name__ == "__main__":
    sample_brief = CampaignBrief(
        product_name="AquaFlow Hydration Elixir",
        product_description="Electrolyte-packed hydration drink designed for long workdays.",
        key_benefits=[
            "Sustained hydration without sugar crash",
            "Fast-absorbing electrolytes",
            "Natural citrus mint flavor",
        ],
        proof_points=[
            "Clinically tested to improve focus by 18%",
            "Backed by sports nutritionists",
            "Recyclable bottle with UV-blocking tint",
        ],
        packaging_details="Frosted teal bottle with orange cap and metallic label strip",
        brand_voice="Professional, energetic, and motivational",
        segments=[
            AudienceSegment(
                label="Office Achievers",
                description="Ambitious professionals powering through meetings and deadlines.",
                primary_goal="Stay sharp and hydrated throughout the workday.",
                pain_point="Afternoon crashes from coffee and sugary drinks.",
                motivation="Want a clean fuel ritual that keeps them in control.",
            ),
            AudienceSegment(
                label="Student Sprinters",
                description="College students balancing classes, study groups, and late-night labs.",
                primary_goal="Maintain focus and energy during packed schedules.",
                pain_point="Dehydration and burnout during long study sessions.",
                motivation="Crave a smart boost that matches their ambition.",
            ),
        ],
    )

    print("🚀 Running Meta Ads Campaign Workflow\n")
    run_response = meta_ads_workflow.run(input=sample_brief)

    if run_response.is_paused:
        raise RuntimeError(
            "Workflow paused unexpectedly. All confirmations should be handled inside the step."
        )

    print("\n✅ Campaign Package Ready\n")
    print(run_response.output)
