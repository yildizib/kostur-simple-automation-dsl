"""The core verbs. A new verb is one module plus one entry here."""
from .add import Add
from .average import Average
from .call import Call
from .choose import Choose
from .count import Count
from .fill import Fill
from .join import Join
from .keep import Keep, Remove
from .match import Match
from .only import Only
from .open import Open
from .pick import Pick
from .save import Save
from .show import Show
from .sort import Sort
from .total import Total

_ALL = (Open(), Call(), Match(), Keep(), Remove(), Fill(), Add(), Choose(), Sort(), Total(), Average(), Count(), Join(), Show(), Save(),
        Only())
CORE_VERBS = {verb.name: verb for verb in _ALL}
VERB_OF = {verb.node: verb for verb in (*_ALL, Pick())}  # `Pick` is written with the word Keep
