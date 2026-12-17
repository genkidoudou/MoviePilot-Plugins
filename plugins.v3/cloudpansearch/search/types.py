# -*- coding: utf-8 -*-
from __future__ import annotations
from dataclasses import dataclass


class SearchSourceError(Exception):
    """网络 / HTTP / 超时失败，应由熔断器记失败。空结果不算失败。"""


@dataclass
class SearchCandidate:
    title: str
    link: str
    password: str = ""
    source: str = ""
    datetime: str = ""
    description: str = ""
