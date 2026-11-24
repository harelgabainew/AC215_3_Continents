"""MS2 supplementation policy for historical baseline tests only."""
from antagonist_api.retrieval import SeriesRetriever as MetadataRetriever
from antagonist_ml.catalog import CATALOG

from .composition import CompositionalGrounder, Unresolved


class SeriesRetriever(MetadataRetriever):
    def retrieve(self, text, top_k=5):
        candidates=self._search(text,top_k)
        try:
            check=CompositionalGrounder(CATALOG['series']).ground(text)
            ids=list(dict.fromkeys(sid for metric in (check.left,check.right) if metric for sid in metric.series))
        except (Unresolved,ValueError,KeyError,IndexError):
            ids=[]
        found={c.series_id for c in candidates}
        for sid in ids:
            if sid not in found:
                exact=self._search(sid,1)
                candidates.extend(c for c in exact if c.series_id==sid)
                found.update(c.series_id for c in exact if c.series_id==sid)
        return candidates
