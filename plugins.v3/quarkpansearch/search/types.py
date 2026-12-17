# -*- coding: utf-8 -*-
from __future__ import annotations
from dataclasses import dataclass

@dataclass
class SearchCandidate:
    title: str
    link: str
    password: str = ""
    source: str = ""
    datetime: str = ""
    description: str = ""
