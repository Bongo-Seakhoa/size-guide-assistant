"""
Persistent profile storage.

Profiles are kept in a single JSON file so the system has no external
dependencies. Each profile is addressable by name and holds a full set
of measurements plus metadata (units, last updated, measurement log for
tracking fluctuation over time).
"""

# Author: Bongo Seakhoa
# Email: Bongokosa@gmail.com

from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from typing import Dict, List, Optional

from .engine import Measurements

_LOCK = threading.Lock()


class ProfileStore:
    def __init__(self, path: str):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"profiles": {}}, f)

    # ---------- low-level IO ----------

    def _read(self) -> Dict:
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: Dict) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self.path)

    # ---------- CRUD ----------

    def list_profiles(self) -> List[str]:
        with _LOCK:
            return list(self._read()["profiles"].keys())

    def get(self, name: str) -> Optional[Dict]:
        with _LOCK:
            return self._read()["profiles"].get(name)

    def save(self, name: str, measurements: Dict, gender: str = "women") -> Dict:
        """Create or update a profile. Appends to the history log."""
        with _LOCK:
            data = self._read()
            existing = data["profiles"].get(name)
            now = datetime.utcnow().isoformat()

            if existing is None:
                existing = {
                    "name": name,
                    "gender": gender,
                    "created_at": now,
                    "updated_at": now,
                    "measurements": measurements,
                    "history": [{"at": now, "measurements": measurements}],
                }
            else:
                existing["gender"] = gender
                existing["updated_at"] = now
                existing["measurements"] = measurements
                existing.setdefault("history", []).append(
                    {"at": now, "measurements": measurements}
                )

            data["profiles"][name] = existing
            self._write(data)
            return existing

    def delete(self, name: str) -> bool:
        with _LOCK:
            data = self._read()
            if name in data["profiles"]:
                del data["profiles"][name]
                self._write(data)
                return True
            return False

    # ---------- helpers ----------

    @staticmethod
    def to_measurements(profile: Dict) -> Measurements:
        m = profile.get("measurements", {})
        return Measurements(
            gender=profile.get("gender", "women"),
            bust=m.get("bust"),
            chest=m.get("chest"),
            underbust=m.get("underbust"),
            waist=m.get("waist"),
            low_waist=m.get("low_waist"),
            hip=m.get("hip"),
            shoulder=m.get("shoulder"),
            neck=m.get("neck"),
            arm_length=m.get("arm_length"),
            inseam=m.get("inseam"),
            outseam=m.get("outseam"),
            thigh=m.get("thigh"),
            height=m.get("height"),
            weight=m.get("weight"),
            foot_length=m.get("foot_length"),
            foot_width=m.get("foot_width"),
        )
