"""
Symbol Mapper for Angel One

Maps human-readable symbols to Angel One exchange tokens.
Supports NSE indices and stocks.
"""

import logging
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)


class SymbolMapper:
    """
    Maps symbols to Angel One tokens and exchange codes.
    
    Example:
        mapper = SymbolMapper()
        token, exchange = mapper.get_token("NIFTY")
        # Returns: ("99926000", "NSE")
    """
    
    # Hardcoded mappings for major indices
    # Format: symbol -> (token, exchange, trading_symbol)
    INDEX_MAPPINGS: Dict[str, Tuple[str, str, str]] = {
        # NSE Indices
        "NIFTY": ("99926000", "NSE", "Nifty 50"),
        "NIFTY50": ("99926000", "NSE", "Nifty 50"),
        "BANKNIFTY": ("99926009", "NSE", "Nifty Bank"),
        "NIFTYBANK": ("99926009", "NSE", "Nifty Bank"),
        "FINNIFTY": ("99926037", "NSE", "Nifty Fin Service"),
        "MIDCPNIFTY": ("99926074", "NSE", "NIFTY MID SELECT"),
        
        # Popular stocks (examples - add more as needed)
        "RELIANCE": ("2885", "NSE", "RELIANCE-EQ"),
        "TCS": ("11536", "NSE", "TCS-EQ"),
        "INFY": ("1594", "NSE", "INFY-EQ"),
        "HDFCBANK": ("1333", "NSE", "HDFCBANK-EQ"),
        "ICICIBANK": ("4963", "NSE", "ICICIBANK-EQ"),
        "SBIN": ("3045", "NSE", "SBIN-EQ"),
        "BHARTIARTL": ("10604", "NSE", "BHARTIARTL-EQ"),
        "ITC": ("1660", "NSE", "ITC-EQ"),
        "KOTAKBANK": ("1922", "NSE", "KOTAKBANK-EQ"),
        "LT": ("11483", "NSE", "LT-EQ"),

        # ETFs for ETF Rotation Strategy (Real tokens from Angel One API)
        # All 43 ETFs with -EQ (Equity) trading symbols
        "ALPHA": ("7412", "NSE", "ALPHA-EQ"),
        "ALPL30IETF": ("22344", "NSE", "ALPL30IETF-EQ"),
        "AUTOBEES": ("7880", "NSE", "AUTOBEES-EQ"),
        "BANKBEES": ("11439", "NSE", "BANKBEES-EQ"),
        "BFSI": ("5220", "NSE", "BFSI-EQ"),
        "COMMOIETF": ("13198", "NSE", "COMMOIETF-EQ"),
        "CONSUMBEES": ("2435", "NSE", "CONSUMBEES-EQ"),
        "CPSEETF": ("2328", "NSE", "CPSEETF-EQ"),
        "EBBETF0433": ("13139", "NSE", "EBBETF0433-EQ"),
        "ESG": ("1200", "NSE", "ESG-EQ"),
        "FMCGIETF": ("5306", "NSE", "FMCGIETF-EQ"),
        "GILT5YBEES": ("3172", "NSE", "GILT5YBEES-EQ"),
        "GOLDBEES": ("14428", "NSE", "GOLDBEES-EQ"),
        "HDFCSML250": ("14233", "NSE", "HDFCSML250-EQ"),
        "HEALTHY": ("6297", "NSE", "HEALTHY-EQ"),
        "HNGSNGBEES": ("18284", "NSE", "HNGSNGBEES-EQ"),
        "ICICIB22": ("522", "NSE", "ICICIB22-EQ"),
        "INFRABEES": ("20072", "NSE", "INFRABEES-EQ"),
        "ITBEES": ("19084", "NSE", "ITBEES-EQ"),
        "JUNIORBEES": ("10939", "NSE", "JUNIORBEES-EQ"),
        "LOWVOLIETF": ("21254", "NSE", "LOWVOLIETF-EQ"),
        "LTGILTBEES": ("17700", "NSE", "LTGILTBEES-EQ"),
        "MAFANG": ("3507", "NSE", "MAFANG-EQ"),
        "MAKEINDIA": ("7979", "NSE", "MAKEINDIA-EQ"),
        "MID150BEES": ("8506", "NSE", "MID150BEES-EQ"),
        "MIDCAP": ("8077", "NSE", "MIDCAP-EQ"),
        "MIDSMALL": ("23855", "NSE", "MIDSMALL-EQ"),
        "MNC": ("10676", "NSE", "MNC-EQ"),
        "MOM100": ("21423", "NSE", "MOM100-EQ"),
        "MOM30IETF": ("10585", "NSE", "MOM30IETF-EQ"),
        "MON100": ("22739", "NSE", "MON100-EQ"),
        "MONIFTY500": ("19237", "NSE", "MONIFTY500-EQ"),
        "MOREALTY": ("23184", "NSE", "MOREALTY-EQ"),
        "MOVALUE": ("10825", "NSE", "MOVALUE-EQ"),
        "NIF100BEES": ("29577", "NSE", "NIF100BEES-EQ"),
        "NIFTYBEES": ("10576", "NSE", "NIFTYBEES-EQ"),
        "PHARMABEES": ("4973", "NSE", "PHARMABEES-EQ"),
        "PSUBNKBEES": ("15032", "NSE", "PSUBNKBEES-EQ"),
        "PVTBANIETF": ("11386", "NSE", "PVTBANIETF-EQ"),
        "SDL26BEES": ("3022", "NSE", "SDL26BEES-EQ"),
        "SILVERBEES": ("8080", "NSE", "SILVERBEES-EQ"),
        "SMALLCAP": ("22832", "NSE", "SMALLCAP-EQ"),
        "TNIDETF": ("8882", "NSE", "TNIDETF-EQ"),
    }
    
    def __init__(self):
        """Initialize the symbol mapper."""
        self._cache: Dict[str, Tuple[str, str, str]] = {}
        logger.info(f"SymbolMapper initialized with {len(self.INDEX_MAPPINGS)} symbols")
    
    def get_token(self, symbol: str, exchange: str = "NSE") -> Tuple[str, str, str]:
        """
        Get Angel One token for a symbol.
        
        Args:
            symbol: Human-readable symbol (e.g., "NIFTY", "RELIANCE")
            exchange: Exchange code (default: "NSE")
            
        Returns:
            Tuple of (token, exchange, trading_symbol)
            
        Raises:
            ValueError: If symbol not found
        """
        # Normalize symbol (uppercase, remove spaces)
        symbol = symbol.upper().strip().replace(" ", "")
        
        # Check cache first
        cache_key = f"{symbol}_{exchange}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # Check hardcoded mappings
        if symbol in self.INDEX_MAPPINGS:
            token, mapped_exchange, trading_symbol = self.INDEX_MAPPINGS[symbol]
            result = (token, mapped_exchange, trading_symbol)
            self._cache[cache_key] = result
            logger.debug(f"Mapped {symbol} -> {token} ({trading_symbol})")
            return result
        
        # Symbol not found
        raise ValueError(
            f"Symbol '{symbol}' not found in mappings. "
            f"Available symbols: {', '.join(sorted(self.INDEX_MAPPINGS.keys()))}"
        )
    
    def get_symbol(self, token: str) -> Optional[str]:
        """
        Reverse lookup: Get symbol from token.
        
        Args:
            token: Angel One token
            
        Returns:
            Symbol name or None if not found
        """
        for symbol, (mapped_token, _, _) in self.INDEX_MAPPINGS.items():
            if mapped_token == token:
                return symbol
        return None
    
    def is_index(self, symbol: str) -> bool:
        """
        Check if symbol is an index (not a stock).
        
        Args:
            symbol: Symbol to check
            
        Returns:
            True if it's an index, False otherwise
        """
        symbol = symbol.upper().strip()
        index_keywords = ["NIFTY", "SENSEX", "BANK", "FIN"]
        return any(keyword in symbol for keyword in index_keywords)
    
    def list_symbols(self, filter_type: Optional[str] = None) -> list:
        """
        List all available symbols.
        
        Args:
            filter_type: Optional filter ("index" or "stock")
            
        Returns:
            List of symbol names
        """
        symbols = list(self.INDEX_MAPPINGS.keys())
        
        if filter_type == "index":
            symbols = [s for s in symbols if self.is_index(s)]
        elif filter_type == "stock":
            symbols = [s for s in symbols if not self.is_index(s)]
        
        return sorted(symbols)
    
    def add_symbol(self, symbol: str, token: str, exchange: str, trading_symbol: str) -> None:
        """
        Add a new symbol mapping (for dynamic additions).
        
        Args:
            symbol: Human-readable symbol
            token: Angel One token
            exchange: Exchange code
            trading_symbol: Trading symbol used by Angel One
        """
        symbol = symbol.upper().strip()
        self.INDEX_MAPPINGS[symbol] = (token, exchange, trading_symbol)
        logger.info(f"Added symbol mapping: {symbol} -> {token}")

