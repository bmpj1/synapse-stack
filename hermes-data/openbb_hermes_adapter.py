"""
OpenBB Hermes Adapter

Thin wrapper connecting Hermes Agent to OpenBB MCP Server.

Responsibilities:
- Discover OpenBB MCP tools
- Map tool calls to skill interface
- Track citation/evidence
- Decorate responses with evidence provenance

This adapter is NOT a reimplementation of OpenBB or OpenBB MCP.
It simply bridges Hermes' skill execution model to OpenBB's tool model.
"""

import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urljoin
import httpx

# Import evidence schema
from evidence_schema import (
    Claim, DataSource, DocumentReference, EvidenceSpan,
    SourceType, DataProvider, ResearchOutput
)

logger = logging.getLogger(__name__)


@dataclass
class MCPToolSchema:
    """Represents a tool discovered from OpenBB MCP server."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    category: str


class OpenBBHermesAdapter:
    """
    Bridge between Hermes skill execution and OpenBB MCP tools.
    
    Usage:
        adapter = OpenBBHermesAdapter(mcp_server_url="http://openbb-mcp:8001")
        
        # Discover available tools
        tools = await adapter.discover_tools(category="equity")
        
        # Execute a tool and get evidence-decorated response
        result = await adapter.execute_tool(
            tool_name="equity_price",
            params={"symbol": "AAPL"},
            track_evidence=True
        )
    """
    
    def __init__(self, mcp_server_url: str, timeout: int = 30):
        """
        Initialize adapter.
        
        Args:
            mcp_server_url: Base URL of OpenBB MCP server (e.g., http://openbb-mcp:8001)
            timeout: HTTP request timeout in seconds
        """
        self.mcp_server_url = mcp_server_url.rstrip("/")
        self.timeout = timeout
        self.http_client = httpx.AsyncClient(timeout=timeout)
        self._tools_cache: Optional[Dict[str, MCPToolSchema]] = None
    
    async def discover_tools(
        self,
        category: Optional[str] = None,
        use_cache: bool = True
    ) -> Dict[str, MCPToolSchema]:
        """
        Discover available OpenBB MCP tools.
        
        Args:
            category: Filter by category (e.g., "equity", "news"). None = all.
            use_cache: Use cached tool list if available.
        
        Returns:
            Dict mapping tool_name -> MCPToolSchema
        """
        if use_cache and self._tools_cache:
            tools = self._tools_cache
        else:
            tools = await self._fetch_tool_list()
            self._tools_cache = tools
        
        if category:
            return {
                name: tool for name, tool in tools.items()
                if tool.category.lower() == category.lower()
            }
        return tools
    
    async def _fetch_tool_list(self) -> Dict[str, MCPToolSchema]:
        """
        Fetch tool definitions from OpenBB MCP server.
        
        Expected endpoint: GET /tools or similar (may vary by MCP version)
        """
        try:
            url = urljoin(self.mcp_server_url, "/tools")
            response = await self.http_client.get(url)
            response.raise_for_status()
            
            data = response.json()
            tools = {}
            
            for tool_data in data.get("tools", []):
                schema = MCPToolSchema(
                    name=tool_data.get("name"),
                    description=tool_data.get("description", ""),
                    input_schema=tool_data.get("input_schema", {}),
                    category=tool_data.get("category", "general")
                )
                tools[schema.name] = schema
            
            logger.info(f"Discovered {len(tools)} OpenBB MCP tools")
            return tools
        
        except Exception as e:
            logger.error(f"Failed to discover tools from {self.mcp_server_url}: {e}")
            raise
    
    async def execute_tool(
        self,
        tool_name: str,
        params: Dict[str, Any],
        track_evidence: bool = True
    ) -> Tuple[Any, Optional[List[Claim]]]:
        """
        Execute an OpenBB MCP tool and optionally track evidence.
        
        Args:
            tool_name: Name of tool to execute (e.g., "equity_price")
            params: Parameters for the tool
            track_evidence: If True, decorate response with Claim objects
        
        Returns:
            (result, claims) where:
            - result: Raw data from OpenBB MCP
            - claims: List of Claim objects if track_evidence=True, else None
        """
        try:
            url = urljoin(self.mcp_server_url, f"/execute/{tool_name}")
            
            response = await self.http_client.post(
                url,
                json={"parameters": params}
            )
            response.raise_for_status()
            data = response.json()
            
            if not track_evidence:
                return data, None
            
            # Extract evidence from tool response
            claims = self._build_claims_from_response(
                tool_name=tool_name,
                params=params,
                response_data=data
            )
            
            logger.info(f"Executed {tool_name}, generated {len(claims)} claim(s)")
            return data, claims
        
        except Exception as e:
            logger.error(f"Failed to execute tool {tool_name}: {e}")
            raise
    
    def _build_claims_from_response(
        self,
        tool_name: str,
        params: Dict[str, Any],
        response_data: Any
    ) -> List[Claim]:
        """
        Build evidence claims from OpenBB MCP tool response.
        
        This is tool-specific. Examples:
        
        - equity_price(symbol="AAPL") → Claim with real-time quote
        - equity_fundamentals(symbol="NVDA") → Multiple Claims (PE, DY, ROE, etc.)
        - news_search(query="AI") → Claims for each article
        """
        claims = []
        now = datetime.utcnow()
        
        # Dispatch to tool-specific claim builder
        if tool_name.startswith("equity_"):
            claims = self._build_equity_claims(tool_name, params, response_data, now)
        elif tool_name.startswith("news_"):
            claims = self._build_news_claims(tool_name, params, response_data, now)
        elif tool_name.startswith("economy_"):
            claims = self._build_economy_claims(tool_name, params, response_data, now)
        
        return claims
    
    def _build_equity_claims(
        self,
        tool_name: str,
        params: Dict[str, Any],
        response_data: Any,
        asserted_at: datetime
    ) -> List[Claim]:
        """Build claims from equity tool responses."""
        claims = []
        symbol = params.get("symbol", "UNKNOWN").upper()
        
        # Real-time price
        if tool_name == "equity_price" and isinstance(response_data, dict):
            price = response_data.get("price")
            if price:
                claims.append(Claim(
                    statement=f"{symbol} trading at ${price}",
                    source_type=SourceType.PRIMARY,
                    data_source=DataSource(
                        provider=DataProvider.OPENBB,
                        endpoint="equity/price",
                        entity_type="ticker",
                        entity_id=symbol,
                        query_params=params
                    ),
                    document=DocumentReference(
                        document_type="real_time_quote",
                        doc_id=f"{symbol}-{asserted_at.isoformat()}",
                        period=asserted_at.date().isoformat(),
                        published_date=asserted_at,
                        url=f"https://openbb.co/quote/{symbol}"
                    ),
                    evidence_span=EvidenceSpan(
                        quote=f"{symbol}: ${price}",
                        page_or_section="Real-time quote",
                        confidence=0.95
                    ),
                    asserted_at=asserted_at
                ))
        
        # Historical prices
        elif tool_name == "equity_historical":
            if isinstance(response_data, list):
                # Take first and last data points to establish range
                if len(response_data) >= 2:
                    first = response_data[0]
                    last = response_data[-1]
                    
                    claims.append(Claim(
                        statement=f"{symbol} price ranged from ${first.get('close')} to ${last.get('close')}",
                        source_type=SourceType.PRIMARY,
                        data_source=DataSource(
                            provider=DataProvider.OPENBB,
                            endpoint="equity/historical",
                            entity_type="ticker",
                            entity_id=symbol,
                            query_params=params
                        ),
                        document=DocumentReference(
                            document_type="historical_prices",
                            doc_id=f"{symbol}-historical-{asserted_at.isoformat()}",
                            period=f"{first.get('date')}-{last.get('date')}",
                            published_date=asserted_at,
                            url=f"https://openbb.co/quote/{symbol}/historical"
                        ),
                        evidence_span=EvidenceSpan(
                            quote=f"Historical range: ${first.get('close')} to ${last.get('close')}",
                            page_or_section="Historical price data",
                            confidence=0.98
                        ),
                        asserted_at=asserted_at
                    ))
        
        return claims
    
    def _build_news_claims(
        self,
        tool_name: str,
        params: Dict[str, Any],
        response_data: Any,
        asserted_at: datetime
    ) -> List[Claim]:
        """Build claims from news tool responses."""
        claims = []
        query = params.get("query", "unknown")
        
        if isinstance(response_data, list):
            for idx, article in enumerate(response_data[:5]):  # Top 5 articles
                claims.append(Claim(
                    statement=article.get("title", "Article"),
                    source_type=SourceType.SECONDARY,
                    data_source=DataSource(
                        provider=DataProvider.GDELT if "gdelt" in tool_name.lower() else DataProvider.OPENBB,
                        endpoint="news/search",
                        entity_type="query",
                        entity_id=query,
                        query_params=params
                    ),
                    document=DocumentReference(
                        document_type="news_article",
                        doc_id=article.get("url", f"article-{idx}"),
                        period=article.get("published_date", asserted_at.date().isoformat()),
                        published_date=asserted_at,
                        url=article.get("url")
                    ),
                    evidence_span=EvidenceSpan(
                        quote=article.get("summary", "See full article"),
                        page_or_section="Article summary",
                        confidence=0.80
                    ),
                    asserted_at=asserted_at
                ))
        
        return claims
    
    def _build_economy_claims(
        self,
        tool_name: str,
        params: Dict[str, Any],
        response_data: Any,
        asserted_at: datetime
    ) -> List[Claim]:
        """Build claims from economy/macro tool responses."""
        claims = []
        
        # Example: GDP, unemployment, etc.
        if isinstance(response_data, dict):
            indicator = params.get("indicator", "economic_data")
            value = response_data.get("value")
            
            if value:
                claims.append(Claim(
                    statement=f"{indicator}: {value}",
                    source_type=SourceType.PRIMARY,
                    data_source=DataSource(
                        provider=DataProvider.OPENBB,
                        endpoint="economy/data",
                        entity_type="indicator",
                        entity_id=indicator,
                        query_params=params
                    ),
                    document=DocumentReference(
                        document_type="economic_indicator",
                        doc_id=f"{indicator}-{asserted_at.isoformat()}",
                        period=response_data.get("period", asserted_at.date().isoformat()),
                        published_date=asserted_at
                    ),
                    evidence_span=EvidenceSpan(
                        quote=f"{indicator}: {value}",
                        page_or_section="Official data",
                        confidence=0.99
                    ),
                    asserted_at=asserted_at
                ))
        
        return claims
    
    async def close(self):
        """Clean up HTTP client."""
        await self.http_client.aclose()


# Hermes skill interface
class OpenBBSkillBase:
    """
    Base class for skills that use OpenBB MCP data.
    
    Subclass this to create specific skills (equity-research, filing-analysis, etc.)
    """
    
    def __init__(self, adapter: OpenBBHermesAdapter):
        self.adapter = adapter
    
    async def execute(self, **kwargs) -> ResearchOutput:
        """
        Execute the skill.
        
        Subclasses should override this.
        
        Returns:
            ResearchOutput with claims and summary
        """
        raise NotImplementedError
    
    def _build_research_output(
        self,
        skill_id: str,
        entity_id: str,
        summary: str,
        claims: List[Claim],
        quality_score: float = 0.75
    ) -> ResearchOutput:
        """Helper to build consistent ResearchOutput."""
        return ResearchOutput(
            skill_id=skill_id,
            entity_id=entity_id,
            summary=summary,
            claims=claims,
            quality_score=quality_score,
            generated_at=datetime.utcnow()
        )


if __name__ == "__main__":
    """Test adapter instantiation"""
    print("OpenBB Hermes Adapter loaded successfully")
    print("Ready for Hermes integration")
