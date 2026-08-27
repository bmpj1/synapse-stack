"""
Equity Research Skill (POC)

A foundational skill that demonstrates:
1. Using OpenBB MCP adapter
2. Evidence-first architecture
3. Hermes skill interface
4. Complete end-to-end flow

Workflow:
- INPUT: ticker symbol
- STEPS:
  1. Resolve entity (validate ticker exists)
  2. Fetch real-time price
  3. Fetch historical data (last 30 days)
  4. Fetch fundamentals
  5. Gather news
  6. Build claims with evidence
  7. Generate summary
- OUTPUT: ResearchOutput with claims, citations, and confidence score

This is a minimal POC. A production equity-research skill would include:
- Technical indicators
- Valuation multiples
- Relative strength vs peers
- Risk analysis
- Catalyst identification
"""

import asyncio
import logging
from typing import List, Optional
from datetime import datetime, timedelta

from openbb_hermes_adapter import OpenBBHermesAdapter, OpenBBSkillBase
from evidence_schema import Claim, ResearchOutput

logger = logging.getLogger(__name__)


class EquityResearchSkill(OpenBBSkillBase):
    """
    Proof-of-concept equity research skill.
    
    Demonstrates:
    - Tool orchestration (price, fundamentals, news)
    - Evidence gathering
    - Citation tracking
    - Confidence scoring
    
    Example:
        adapter = OpenBBHermesAdapter("http://openbb-mcp:8001")
        skill = EquityResearchSkill(adapter)
        result = await skill.execute(ticker="AAPL")
        print(result.summary)
        for claim in result.claims:
            print(f"- {claim.statement}")
    """
    
    SKILL_ID = "equity-research"
    
    def __init__(self, adapter: OpenBBHermesAdapter):
        super().__init__(adapter)
        self.ticker: Optional[str] = None
        self.claims: List[Claim] = []
    
    async def execute(self, ticker: str) -> ResearchOutput:
        """
        Execute equity research workflow.
        
        Args:
            ticker: Stock symbol (e.g., "AAPL", "NVDA")
        
        Returns:
            ResearchOutput with evidence-backed claims
        """
        self.ticker = ticker.upper()
        self.claims = []
        
        logger.info(f"Starting equity research for {self.ticker}")
        
        try:
            # Step 1: Validate ticker exists by attempting price fetch
            logger.info(f"Step 1: Validating ticker {self.ticker}")
            await self._fetch_price()
            
            # Step 2: Fetch historical data
            logger.info(f"Step 2: Fetching historical data for {self.ticker}")
            await self._fetch_historical()
            
            # Step 3: Fetch fundamentals
            logger.info(f"Step 3: Fetching fundamentals for {self.ticker}")
            await self._fetch_fundamentals()
            
            # Step 4: Fetch relevant news
            logger.info(f"Step 4: Fetching news for {self.ticker}")
            await self._fetch_news()
            
            # Step 5: Build summary
            summary = self._build_summary()
            
            # Step 6: Calculate quality score
            quality_score = self._calculate_quality_score()
            
            logger.info(f"Completed equity research for {self.ticker}: {len(self.claims)} claims")
            
            return self._build_research_output(
                skill_id=self.SKILL_ID,
                entity_id=self.ticker,
                summary=summary,
                claims=self.claims,
                quality_score=quality_score
            )
        
        except Exception as e:
            logger.error(f"Failed to execute equity research for {self.ticker}: {e}")
            
            # Return partial result even on error
            return ResearchOutput(
                skill_id=self.SKILL_ID,
                entity_id=self.ticker,
                summary=f"Research incomplete due to error: {str(e)}",
                claims=self.claims,
                quality_score=0.0,
                generated_at=datetime.utcnow()
            )
    
    async def _fetch_price(self) -> None:
        """Fetch real-time stock price."""
        try:
            data, claims = await self.adapter.execute_tool(
                tool_name="equity_price",
                params={"symbol": self.ticker},
                track_evidence=True
            )
            
            if claims:
                self.claims.extend(claims)
                logger.info(f"Fetched price for {self.ticker}: {len(claims)} claim(s)")
        
        except Exception as e:
            logger.warning(f"Failed to fetch price for {self.ticker}: {e}")
    
    async def _fetch_historical(self) -> None:
        """Fetch historical price data (30 days)."""
        try:
            period_days = 30
            data, claims = await self.adapter.execute_tool(
                tool_name="equity_historical",
                params={
                    "symbol": self.ticker,
                    "days": period_days,
                    "interval": "daily"
                },
                track_evidence=True
            )
            
            if claims:
                self.claims.extend(claims)
                logger.info(f"Fetched historical data for {self.ticker}: {len(claims)} claim(s)")
        
        except Exception as e:
            logger.warning(f"Failed to fetch historical data for {self.ticker}: {e}")
    
    async def _fetch_fundamentals(self) -> None:
        """Fetch company fundamentals (P/E, dividend yield, etc.)."""
        try:
            data, claims = await self.adapter.execute_tool(
                tool_name="equity_fundamentals",
                params={"symbol": self.ticker},
                track_evidence=True
            )
            
            if claims:
                self.claims.extend(claims)
                logger.info(f"Fetched fundamentals for {self.ticker}: {len(claims)} claim(s)")
        
        except Exception as e:
            logger.warning(f"Failed to fetch fundamentals for {self.ticker}: {e}")
    
    async def _fetch_news(self) -> None:
        """Fetch recent news articles about the company."""
        try:
            # Try ticker-specific news
            data, claims = await self.adapter.execute_tool(
                tool_name="news_search",
                params={
                    "query": self.ticker,
                    "limit": 5,
                    "min_score": 0.5
                },
                track_evidence=True
            )
            
            if claims:
                self.claims.extend(claims)
                logger.info(f"Fetched news for {self.ticker}: {len(claims)} claim(s)")
        
        except Exception as e:
            logger.warning(f"Failed to fetch news for {self.ticker}: {e}")
    
    def _build_summary(self) -> str:
        """Build narrative summary from collected data."""
        if not self.claims:
            return f"Unable to gather data for {self.ticker}"
        
        # Extract key facts from claims
        price_claims = [c for c in self.claims if "price" in c.statement.lower()]
        news_claims = [c for c in self.claims if c.source_type.value == "secondary"]
        
        summary = f"**Equity Research: {self.ticker}**\n\n"
        
        if price_claims:
            summary += f"**Current Valuation**: {price_claims[0].statement}\n\n"
        
        if news_claims:
            summary += f"**Recent Developments** ({len(news_claims)} articles)\n"
            for news in news_claims[:3]:
                summary += f"- {news.statement}\n"
            summary += "\n"
        
        summary += f"**Evidence Quality**: {len(self.claims)} verified claim(s) with full provenance\n"
        summary += f"**Sources**: "
        
        providers = set(c.data_source.provider.value for c in self.claims)
        summary += ", ".join(providers)
        
        return summary
    
    def _calculate_quality_score(self) -> float:
        """
        Calculate confidence score based on:
        - Number of claims gathered
        - Diversity of sources
        - Average confidence of individual claims
        
        Scale: 0.0 (no data) to 1.0 (excellent data)
        """
        if not self.claims:
            return 0.0
        
        # Source diversity bonus
        providers = set(c.data_source.provider.value for c in self.claims)
        source_score = min(1.0, len(providers) / 3)  # Up to 3 providers
        
        # Claim confidence average
        avg_claim_confidence = sum(
            c.evidence_span.confidence for c in self.claims
        ) / len(self.claims)
        
        # Source type distribution (prefer primary sources)
        primary_ratio = sum(
            1 for c in self.claims if c.source_type.value == "primary"
        ) / len(self.claims)
        
        # Composite score
        quality_score = (
            source_score * 0.3 +  # Diversity
            avg_claim_confidence * 0.4 +  # Confidence
            primary_ratio * 0.3  # Primary sources
        )
        
        return round(quality_score, 2)


async def test_equity_research():
    """Test the equity research skill."""
    
    # Initialize adapter (assumes OpenBB MCP is running)
    adapter = OpenBBHermesAdapter(
        mcp_server_url="http://localhost:8001",
        timeout=30
    )
    
    # Create skill
    skill = EquityResearchSkill(adapter)
    
    # Execute for test ticker
    result = await skill.execute(ticker="AAPL")
    
    print("=" * 70)
    print("EQUITY RESEARCH RESULT")
    print("=" * 70)
    print(result.summary)
    print("\n" + "=" * 70)
    print(f"EVIDENCE ({len(result.claims)} claims)")
    print("=" * 70)
    
    for i, claim in enumerate(result.claims, 1):
        print(f"\n[{i}] {claim.statement}")
        print(f"    Source: {claim.source_type.value.upper()}")
        print(f"    Provider: {claim.data_source.provider.value}")
        print(f"    Document: {claim.document.document_type}")
        print(f"    Quote: \"{claim.evidence_span.quote}\"")
        print(f"    Confidence: {claim.evidence_span.confidence * 100:.0f}%")
    
    print("\n" + "=" * 70)
    print(f"QUALITY SCORE: {result.quality_score * 100:.0f}%")
    print("=" * 70)
    
    await adapter.close()


if __name__ == "__main__":
    # Note: This test requires OpenBB MCP server running locally
    # For now, just load and verify the module
    print("Equity Research Skill loaded successfully")
    print("To run tests, start OpenBB MCP server and uncomment test_equity_research() call")
