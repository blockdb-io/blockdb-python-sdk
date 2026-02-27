"""Top-level EVM client that aggregates all EVM sub-clients."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .entities._client import EntitiesClient
from .lineage._client import LineageClient
from .prices._client import PricesClient
from .primitives._client import PrimitivesClient
from .reserves._client import ReservesClient
from .swaps._client import SwapsClient
from .transfers._client import TransfersClient
from .tvl._client import TvlClient
from .verification._client import VerificationClient
from .yields._client import YieldsClient

if TYPE_CHECKING:
    from .._transport import AsyncTransport


class EvmClient:
    """Namespace that groups all BlockDB EVM endpoint clients.

    Access via :attr:`BlockDbClient.evm`.

    Example::

        client.evm.primitives.get_blocks(...)
        client.evm.prices.get_crypto_ohlc(...)
        client.evm.lineage.get_record(...)
    """

    def __init__(self, transport: "AsyncTransport") -> None:
        self.primitives = PrimitivesClient(transport)
        self.entities = EntitiesClient(transport)
        self.reserves = ReservesClient(transport)
        self.swaps = SwapsClient(transport)
        self.yields = YieldsClient(transport)
        self.prices = PricesClient(transport)
        self.lineage = LineageClient(transport)
        self.verification = VerificationClient(transport)
        self.transfers = TransfersClient(transport)
        self.tvl = TvlClient(transport)
