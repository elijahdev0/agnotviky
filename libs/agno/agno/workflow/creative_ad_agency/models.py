"""Data models supporting the AI Creative Ad Agency workflow."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, validator


class FunnelStage(str, Enum):
    """Stages of the conversion funnel."""

    TOF = "TOF"  # Top of funnel
    MOF = "MOF"  # Middle of funnel
    BOF = "BOF"  # Bottom of funnel


class DialSettings(BaseModel):
    """Run-time configuration dials controlling safety and brand rigidity."""

    compliance: int = Field(..., ge=1, le=5)
    brand_style: int = Field(..., ge=1, le=5)


class BrandProfile(BaseModel):
    """Immutable brand definition supplied by the operator."""

    brand_id: str
    name: str
    logo_url: Optional[str] = None
    fonts: List[str] = Field(default_factory=list)
    colors: List[str] = Field(default_factory=list)
    tone: str
    copy_guidelines: List[str] = Field(default_factory=list)
    best_performing_ads: List[str] = Field(default_factory=list)
    overused_angles: List[str] = Field(default_factory=list)


class LedgerEntry(BaseModel):
    """Captured usage of creative angles to avoid immediate repetition."""

    concept_id: str
    persona: str
    funnel_stage: FunnelStage
    hook: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class BrandHistory(BaseModel):
    """Aggregated learning about what works and fatigues for the brand."""

    resonant_hooks: List[str] = Field(default_factory=list)
    fatigued_patterns: List[str] = Field(default_factory=list)
    policy_flags: List[str] = Field(default_factory=list)


class BrandContainer(BaseModel):
    """Bundle of brand profile, historical ledger, and learnings."""

    profile: BrandProfile
    ledger: List[LedgerEntry] = Field(default_factory=list)
    history: BrandHistory = Field(default_factory=BrandHistory)

    def register_concept(self, concept_id: str, persona: str, stage: FunnelStage, hook: str) -> None:
        self.ledger.append(
            LedgerEntry(concept_id=concept_id, persona=persona, funnel_stage=stage, hook=hook)
        )


class ProductBrief(BaseModel):
    """Structured snapshot of the product being advertised."""

    name: str
    url: str
    price: Optional[str] = None
    headline: Optional[str] = None
    description: Optional[str] = None
    features: List[str] = Field(default_factory=list)
    benefits: List[str] = Field(default_factory=list)
    reviews: List[str] = Field(default_factory=list)
    faqs: List[str] = Field(default_factory=list)


class ProductKnowledgeBase(BaseModel):
    """Synthesised knowledge base used by downstream agents."""

    summary: str
    unique_selling_points: List[str]
    objections: List[str]
    proof_points: List[str]
    voice_of_customer: List[str]


class CompetitorInsight(BaseModel):
    """Competitor artefact used to carve positioning."""

    name: str
    headline: str
    claim: str
    price_point: Optional[str] = None
    visual_style: Optional[str] = None


class CompetitorScan(BaseModel):
    """Aggregate competitive overview."""

    competitors: List[CompetitorInsight]
    differentiators: List[str]


class PersonaProfile(BaseModel):
    """Persona definition with funnel placement."""

    name: str
    description: str
    pains: List[str]
    desires: List[str]
    funnel_stage: FunnelStage


class FunnelMessagingMap(BaseModel):
    """Mapping of funnel stages to messaging requirements."""

    stage: FunnelStage
    problem: str
    promise: str
    proof: str
    call_to_action: str


class AudiencePlan(BaseModel):
    """Output of the audience profiler and funnel mapper."""

    personas: List[PersonaProfile]
    funnel_map: List[FunnelMessagingMap]


class PolicyConstraint(BaseModel):
    """Single policy control pertaining to compliance dial."""

    code: str
    description: str
    severity: str


class PolicyPack(BaseModel):
    """Policy routing outcome dependent on platform and compliance dial."""

    compliance_rating: int
    hard_bans: List[PolicyConstraint] = Field(default_factory=list)
    soft_flags: List[PolicyConstraint] = Field(default_factory=list)
    guidance: List[str] = Field(default_factory=list)


class CreativeConcept(BaseModel):
    """One creative direction proposed by the master agency."""

    concept_id: str
    hook: str
    single_main_message: str
    proof_point: str
    persona: str
    funnel_stage: FunnelStage
    call_to_action: str
    risk_level: int = Field(..., ge=1, le=5)
    predicted_performance: float = Field(..., ge=0, le=1)
    creative_notes: List[str] = Field(default_factory=list)

    @validator("hook")
    def hook_length(cls, value: str) -> str:
        words = [word for word in value.split() if word.strip()]
        if len(words) > 5:
            raise ValueError("Hook must be expressed in 5 words or fewer")
        return value


class ConceptBundle(BaseModel):
    """Group of concepts with ranking for control point selection."""

    concepts: List[CreativeConcept]

    def ranked(self) -> List[CreativeConcept]:
        return sorted(self.concepts, key=lambda c: c.predicted_performance, reverse=True)


class CopyPackage(BaseModel):
    """Copywriter outputs per concept."""

    concept_id: str
    funnel_stage: FunnelStage
    headlines: List[str] = Field(..., min_items=5, max_items=5)
    primary_texts: Dict[str, str]
    calls_to_action: List[str]


class VisualSpec(BaseModel):
    """Structured visual brief for image generation."""

    concept_id: str
    subject: str
    scene: str
    composition: str
    lighting: str
    style: str
    color_palette: List[str]
    brand_anchors: List[str]
    negative_prompts: List[str]
    text_placement: str
    base_aspect_ratio: str
    seed: int


class StyleGateReport(BaseModel):
    """Result of enforcing the brand style dial."""

    concept_id: str
    adjustments: List[str] = Field(default_factory=list)
    palette_locked: bool = False
    fonts_locked: bool = False


class StyledVisual(BaseModel):
    """Container tying adjusted visual specs with audit trail."""

    spec: VisualSpec
    report: StyleGateReport


class ImageAsset(BaseModel):
    """Metadata describing the synthesized image."""

    concept_id: str
    artifact_id: str
    prompt: str
    seed: int
    aspect_ratio: str
    notes: List[str] = Field(default_factory=list)


class LayoutComposition(BaseModel):
    """Placement metadata for copy on top of the image."""

    concept_id: str
    headline_zone: str
    body_zone: str
    logo_zone: str
    cta_zone: str
    ratio: str
    compliance_notes: List[str] = Field(default_factory=list)


class QAFlag(BaseModel):
    """Single issue flagged during creative QA."""

    category: str
    detail: str
    blocking: bool = False
    resolved: bool = False


class QAResult(BaseModel):
    """Creative gate output capturing issues and resolutions."""

    concept_id: str
    passed: bool
    flags: List[QAFlag] = Field(default_factory=list)
    adjustments_applied: List[str] = Field(default_factory=list)


class AspectRatioVariant(BaseModel):
    """Recomposed asset metadata per aspect ratio."""

    ratio: str
    prompt_tweaks: List[str]
    layout_notes: List[str]


class ExperimentPlan(BaseModel):
    """Optional experimentation roadmap for campaign launch."""

    enabled: bool
    hypothesis: str
    variants: Dict[str, str]
    utm_parameters: Dict[str, str]
    approval_required: bool = False


class PerformanceUpdate(BaseModel):
    """Learning loop adjustments based on downstream results."""

    new_resonant_hooks: List[str] = Field(default_factory=list)
    fatigued_angles: List[str] = Field(default_factory=list)
    policy_notes: List[str] = Field(default_factory=list)


class OperatorDecisions(BaseModel):
    """Human control points captured up-front for deterministic execution."""

    approved_concept_ids: Optional[List[str]] = None
    approve_final_ad: bool = True
    final_rejection_reason: Optional[str] = None
    approve_experiment_plan: bool = True
    preferred_ratios: Optional[List[str]] = None


class CreativeAdAgencyWorkflowInput(BaseModel):
    """Structured input schema for the complete workflow run."""

    brand: BrandProfile
    product: ProductBrief
    dial_settings: DialSettings
    operator_decisions: OperatorDecisions = Field(default_factory=OperatorDecisions)
    audience_overrides: Optional[List[PersonaProfile]] = None
    request_experiments: bool = False


class CreativeAssetPackage(BaseModel):
    """Final export payload delivered to operators."""

    brand: BrandProfile
    dial_settings: DialSettings
    concept_id: str
    persona: str
    funnel_stage: FunnelStage
    copy: CopyPackage
    visual_spec: VisualSpec
    image: ImageAsset
    layout: LayoutComposition
    qa: QAResult
    aspect_ratios: List[AspectRatioVariant]


class CreativeAdAgencyWorkflowOutput(BaseModel):
    """Workflow level output summarising all generated artefacts."""

    brand_container: BrandContainer
    knowledge_base: ProductKnowledgeBase
    competitor_scan: CompetitorScan
    audience_plan: AudiencePlan
    policy_pack: PolicyPack
    concepts: ConceptBundle
    selected_concepts: List[str]
    assets: List[CreativeAssetPackage]
    experiment_plan: ExperimentPlan
    performance_update: PerformanceUpdate
