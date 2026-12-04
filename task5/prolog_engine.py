"""Thin wrapper around SWI-Prolog so the rest of the code doesn't care
whether janus_swi or pyswip is installed."""
from pathlib import Path


class PrologEngine:
    def __init__(self, kb_path):
        kb_path = str(Path(kb_path).resolve())
        try:
            import janus_swi as janus
            janus.consult(kb_path)
            self._janus = janus
            self.backend = "janus_swi"
        except ImportError:
            from pyswip import Prolog
            self._prolog = Prolog()
            self._prolog.consult(kb_path)
            self._janus = None
            self.backend = "pyswip"

    def ask(self, query):
        """Yes/no query. Returns True or False. Raises on a Prolog error."""
        if self._janus:
            return bool(self._janus.query_once(query)["truth"])
        return bool(list(self._prolog.query(query, maxresult=1)))

    def find(self, query, var):
        """All values of `var` that make `query` true, sorted and de-duplicated."""
        if self._janus:
            sols = self._janus.query(query)
        else:
            sols = self._prolog.query(query)
        values = set()
        for sol in sols:
            if var not in sol:
                raise ValueError(f"Variable {var} does not appear in the query")
            values.add(str(sol[var]))
        return sorted(values)
