from sqlalchemy import Column, DateTime, Integer, String, Text

from database.connection import Base

# What condition the machine is in during a recording.
# NORMAL recordings are also used as commissioning data for the baseline.
RECORDING_LABELS = [
    "NORMAL",
    "IMBALANCE",       # e.g. small mass added to a fan blade / pulley
    "MISALIGNMENT",
    "LOOSENESS",       # e.g. mounting bolts loosened
    "BEARING",
    "BELT_PULLEY",
    "ELECTRICAL",
    "OTHER",
]


class Recording(Base):
    """
    A labelled experiment: "from START to STOP, machine X was in condition Y".

    The feature windows themselves are already stored in feature_records;
    a recording only marks the time range and its ground-truth label, so the
    evaluation script can build a labelled dataset (Paper 2, Section IX).
    One recording = one "run": train/test splits are made by run, never by
    window, to avoid data leakage.
    """

    __tablename__ = "recordings"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), nullable=False, index=True)
    label = Column(String(30), nullable=False)
    severity = Column(String(30), nullable=True)      # free text, e.g. "5 g on blade 2"
    notes = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=False)     # UTC
    ended_at = Column(DateTime, nullable=True)        # UTC; NULL while recording
    created_by = Column(String(255), nullable=False)  # user email
