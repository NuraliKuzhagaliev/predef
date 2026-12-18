"""CICIDS2017 adapter placeholder.

Deliberately not implemented: there is no CICIDS2017 data or model in this repository, and
its CICFlowMeter columns are not semantically identical to UNSW-NB15's. A cross-dataset
model needs a documented feature mapping first; until then uploads in this format are
rejected with a clear message instead of being forced through the UNSW-NB15 model.
"""

from __future__ import annotations

from app.adapters.base import AdapterError, DatasetAdapter, InputReport


class Cicids2017Adapter(DatasetAdapter):
    id = "cicids2017"
    name = "CICIDS2017 (CICFlowMeter CSV)"
    status = "planned"
    description = ("Planned core dataset. Not available: the dataset has not been added to the "
                   "project and no model trained on it exists.")
    notes = ("Cross-dataset evaluation will use only semantically compatible features, with every "
             "mapping documented; label sets differ and are handled per dataset.",)

    def inspect(self, frame, known_categories=None) -> InputReport:
        raise AdapterError("CICIDS2017 is planned but not implemented yet: no CICIDS2017 data or "
                           "model is present in this project.")

    def to_model_frame(self, frame):
        raise AdapterError("CICIDS2017 is planned but not implemented yet.")
