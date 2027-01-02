"""Turns text into a vector: a list of numbers that can be compared.

This is a small stand-in for an embedding model. It needs no download and always
gives the same result, but it only matches words, not meaning. Each version
arranges the numbers differently, as two real embedding models would.
"""
import hashlib
import math

from app.retriever import tokens

SIZE = 512
VERSIONS = ("words-v1", "words-v2")


def embed(text, version):
    if version not in VERSIONS:
        raise ValueError(f"unknown embedding version: {version}")
    numbers = [0.0] * SIZE
    for word in tokens(text):
        h = int(hashlib.sha256(f"{version}:{word}".encode()).hexdigest(), 16)
        numbers[h % SIZE] += 1 if (h >> 64) % 2 else -1
    length = math.sqrt(sum(n * n for n in numbers)) or 1
    return "[" + ",".join(f"{n / length:.5f}" for n in numbers) + "]"      # the form pgvector reads
