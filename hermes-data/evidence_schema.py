"""
Evidence Schema for Synapse Intelligence

Core principle: NO CLAIM WITHOUT SOURCE

Every claim must be traceable to a primary or secondary source,
with full provenance tracking.
"""

from dataclasses import dataclass, asdict
from typing import Optional, List, Literal
from enum import Enum
from datetime import datetime


class SourceType(str, Enum):
    """Classification of evidence source credibility."""
    PRIMARY = "primary"  # SEC filings, official company reports, government data
    SECONDARY = "secondary"  # Financial news, reputable analysis
    TERTIARY = "tertiary"  # Blogs, social, aggregators (rarely use alone)


class DataProvider(str, Enum):
    """Data provider/MCP source identifier."""
    OPENBB = "openbb"
    SEC_EDGAR = "sec_edgar"
    GDELT = "gdelt"
    OBSIDIAN_VAULT = "obsidian_vault"
    MANUAL = "manual"


@dataclass
class DataSource:
    """
    Identifies where a piece of data came from.
    
    Example:
        DataSource(
            provider=DataProvider.OPENBB,
            endpoint="equity/price",
            entity_type="ticker",
            entity_id="NVDA"
        )
    """
    provider: DataProvider
    endpoint: str  # e.g., "equity/price", "10-q", "news/search"
    entity_type: str  # ticker, company_name, cik, etc.
    entity_id: str  # NVDA, APPLE INC, 0000789019, etc.
    query_params: Optional[dict] = None  # e.g., {"period": "quarterly", "limit": 5}


@dataclass
class DocumentReference:
    """
    Identifies a specific document containing evidence.
    
    Example:
        DocumentReference(
            document_type="10-Q",
            doc_id="0000789019-26-000042",  # SEC accession number
            period="2026-Q2",
            published_date="2026-08-15"
        )
    """
    document_type: str  # 10-Q, 10-K, 8-K, annual_report, news_article, etc.
    doc_id: str  # SEC accession number, news article ID, etc.
    period: str  # fiscal period, filing date, publication date
    published_date: datetime
    url: Optional[str] = None  # Direct link to source


@dataclass
class EvidenceSpan:
    """
    Pinpoints the exact text/location in a document that supports a claim.
    
    Example:
        EvidenceSpan(
            quote="Revenue increased 65% YoY to $60.9 billion",
            page_or_section="Management's Discussion and Analysis",
            confidence=0.98
        )
    """
    quote: str  # Exact text from source
    page_or_section: str  # "Page 5", "MD&A", "Section 3.1", etc.
    confidence: float  # 0.0 to 1.0 — how certain is this the right evidence


@dataclass
class Claim:
    """
    A single factual statement with full provenance.
    
    Example usage:
        claim = Claim(
            statement="NVIDIA reported revenue growth of 65% in Q2 2026",
            source_type=SourceType.PRIMARY,
            data_source=DataSource(
                provider=DataProvider.SEC_EDGAR,
                endpoint="filing",
                entity_type="ticker",
                entity_id="NVDA"
            ),
            document=DocumentReference(
                document_type="10-Q",
                doc_id="0000789019-26-000042",
                period="2026-Q2",
                published_date=datetime(2026, 8, 15)
            ),
            evidence_span=EvidenceSpan(
                quote="Revenue increased to $60.9 billion, up 65% year-over-year",
                page_or_section="MD&A - Results of Operations",
                confidence=0.99
            )
        )
    """
    statement: str  # The claim itself
    source_type: SourceType  # PRIMARY, SECONDARY, or TERTIARY
    data_source: DataSource  # Where did this come from (tool/API)?
    document: DocumentReference  # What document contains it?
    evidence_span: EvidenceSpan  # Where in the document is it?
    asserted_at: datetime  # When was this claim extracted/verified?
    
    def to_dict(self):
        """Convert to JSON-serializable dict."""
        return {
            "statement": self.statement,
            "source_type": self.source_type.value,
            "data_source": {
                "provider": self.data_source.provider.value,
                "endpoint": self.data_source.endpoint,
                "entity_type": self.data_source.entity_type,
                "entity_id": self.data_source.entity_id,
                "query_params": self.data_source.query_params,
            },
            "document": {
                "document_type": self.document.document_type,
                "doc_id": self.document.doc_id,
                "period": self.document.period,
                "published_date": self.document.published_date.isoformat(),
                "url": self.document.url,
            },
            "evidence_span": {
                "quote": self.evidence_span.quote,
                "page_or_section": self.evidence_span.page_or_section,
                "confidence": self.evidence_span.confidence,
            },
            "asserted_at": self.asserted_at.isoformat(),
        }


@dataclass
class ResearchOutput:
    """
    Complete output from a research skill.
    
    Combines narrative summary with fully-traced claims.
    """
    skill_id: str  # e.g., "equity-research", "filing-analysis"
    entity_id: str  # What we analyzed (ticker, company name, etc.)
    summary: str  # Narrative summary for human reading
    claims: List[Claim]  # All supporting claims with provenance
    quality_score: float  # 0.0 to 1.0 - how confident is this analysis?
    generated_at: datetime
    
    def to_dict(self):
        """Convert to JSON-serializable dict."""
        return {
            "skill_id": self.skill_id,
            "entity_id": self.entity_id,
            "summary": self.summary,
            "claims": [c.to_dict() for c in self.claims],
            "quality_score": self.quality_score,
            "generated_at": self.generated_at.isoformat(),
        }


# Example: Apple stock price claim
EXAMPLE_APPLE_PRICE = Claim(
    statement="Apple (AAPL) trading at $230.45 USD",
    source_type=SourceType.PRIMARY,
    data_source=DataSource(
        provider=DataProvider.OPENBB,
        endpoint="equity/price",
        entity_type="ticker",
        entity_id="AAPL",
        query_params={"date": "2026-08-27"}
    ),
    document=DocumentReference(
        document_type="real_time_quote",
        doc_id="AAPL-2026-08-27T15:35:00Z",
        period="2026-08-27",
        published_date=datetime(2026, 8, 27, 15, 35, 0),
        url="https://openbb.co/quote/AAPL"
    ),
    evidence_span=EvidenceSpan(
        quote="AAPL: 230.45",
        page_or_section="Real-time quote section",
        confidence=0.95
    ),
    asserted_at=datetime(2026, 8, 27, 15, 35, 17)
)

# Example: NVIDIA Q2 revenue claim
EXAMPLE_NVDA_REVENUE = Claim(
    statement="NVIDIA reported Q2 2026 revenue of $60.9 billion, up 65% YoY",
    source_type=SourceType.PRIMARY,
    data_source=DataSource(
        provider=DataProvider.SEC_EDGAR,
        endpoint="filing",
        entity_type="ticker",
        entity_id="NVDA",
        query_params={"form": "10-Q", "fiscal_period": "Q2"}
    ),
    document=DocumentReference(
        document_type="10-Q",
        doc_id="0000789019-26-000042",
        period="2026-Q2",
        published_date=datetime(2026, 8, 20),
        url="https://www.sec.gov/cgi-bin/viewer?action=view&cik=789019&accession_number=0000789019-26-000042"
    ),
    evidence_span=EvidenceSpan(
        quote="Total revenue increased to $60.9 billion, up 65% from $36.9 billion in the prior year",
        page_or_section="MD&A - Results of Operations",
        confidence=0.99
    ),
    asserted_at=datetime(2026, 8, 27, 15, 35, 17)
)


if __name__ == "__main__":
    """Test examples"""
    import json
    
    print("=" * 60)
    print("APPLE PRICE CLAIM")
    print("=" * 60)
    print(json.dumps(EXAMPLE_APPLE_PRICE.to_dict(), indent=2))
    
    print("\n" + "=" * 60)
    print("NVDA REVENUE CLAIM")
    print("=" * 60)
    print(json.dumps(EXAMPLE_NVDA_REVENUE.to_dict(), indent=2))
