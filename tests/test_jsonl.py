"""JSONL requires some slightly special handling. Let's make sure
any exceptions to the rule work here.
"""

import bz2
import gzip
import sys

import pytest

from src.jsonid import (
    compressionlib,
    file_processing,
    jsonid,
    output,
    registry,
    registry_class,
)

jsonl_1_valid = """
 1
 2
 3
"""
jsonl_2_valid = """
[1]
[2]
[3]
"""
jsonl_3_valid = """
{"hello": "world"}
{"world": "hello"}
"""
jsonl_4_invalid = ""
jsonl_5_single_line = "[1, 2, 3]"

jsonl_tests = [
    (jsonl_1_valid, True, registry.DOCTYPE_JSONL),
    (jsonl_2_valid, True, registry.DOCTYPE_JSONL),
    (jsonl_3_valid, True, registry.DOCTYPE_JSONL),
    (jsonl_4_invalid, False, False),
    (jsonl_5_single_line, True, registry.DOCTYPE_JSONL),
]


@pytest.mark.parametrize("content, validity, doctype", jsonl_tests)
def test_jsonl_processing(content, validity, doctype):
    """Ensure that JSONL processing worrks as expected."""
    valid, _, doctype_res = file_processing._jsonl_processing(content)
    assert valid == validity
    assert doctype_res == doctype


bz_tests = [
    (jsonl_1_valid, registry.DOCTYPE_JSONL, compressionlib.COMPRESSED_BZIP2),
    (jsonl_2_valid, registry.DOCTYPE_JSONL, compressionlib.COMPRESSED_BZIP2),
    (jsonl_3_valid, registry.DOCTYPE_JSONL, compressionlib.COMPRESSED_BZIP2),
    (jsonl_4_invalid, None, None),
    (jsonl_5_single_line, None, compressionlib.COMPRESSED_BZIP2),
]


@pytest.mark.skipif(
    sys.platform.startswith("win"), reason="python-magic incompatibilties"
)
@pytest.mark.parametrize("content, doctype, compression", bz_tests)
@pytest.mark.asyncio
async def test_bz_jsonl(tmp_path, content, doctype, compression):
    """Make sure we can unpack bzip content and identify its base
    format.
    """
    test_dir = tmp_path / "jsonl_tests"
    test_dir.mkdir()
    bz = bz2.compress(content.encode())
    test_path = test_dir / "test_filename.jsonl.bz"
    test_path.write_bytes(bz)
    res = await file_processing.identify_plaintext_bytestream(
        test_path, jsonid.decode_strategies
    )
    assert res.doctype == doctype
    assert res.compression == compression


gz_tests = [
    (jsonl_1_valid, registry.DOCTYPE_JSONL, compressionlib.COMPRESSED_GZIP),
    (jsonl_2_valid, registry.DOCTYPE_JSONL, compressionlib.COMPRESSED_GZIP),
    (jsonl_3_valid, registry.DOCTYPE_JSONL, compressionlib.COMPRESSED_GZIP),
    (jsonl_4_invalid, None, None),
    (jsonl_5_single_line, None, compressionlib.COMPRESSED_GZIP),
]


@pytest.mark.skipif(
    sys.platform.startswith("win"), reason="python-magic incompatibilties"
)
@pytest.mark.parametrize("content, doctype, compression", gz_tests)
@pytest.mark.asyncio
async def test_gz_jsonl(tmp_path, content, doctype, compression):
    """Make sure we can unpack gzip content and identify its base
    format.
    """
    test_dir = tmp_path / "jsonl_tests"
    test_dir.mkdir()
    test_path = test_dir / "test_filename.jsonl.gz"
    with gzip.open(test_path, "wb") as f:
        f.write(content.encode())
    res = await file_processing.identify_plaintext_bytestream(
        test_path, jsonid.decode_strategies
    )
    assert res.doctype == doctype
    assert res.compression == compression


@pytest.mark.skipif(
    sys.platform.startswith("win"), reason="python-magic incompatibilties"
)
@pytest.mark.asyncio
async def test_gz_single_json_not_identified_as_json(tmp_path):
    """Gzipped single JSON objects should not be identified as JSON."""
    payload = (
        '{"tldrawFileFormatVersion": 1, '
        '"schema": {"schemaVersion": 2}, "records": []}'
    )
    test_path = tmp_path / "tldraw.gz"
    with gzip.open(test_path, "wb") as f:
        f.write(payload.encode("utf-8"))
    res = await file_processing.identify_plaintext_bytestream(
        test_path, jsonid.decode_strategies
    )
    assert res.valid is False
    assert res.doctype is None
    assert res.compression == compressionlib.COMPRESSED_GZIP


def test_build_identifier_compressed_mime_is_list():
    """build_identifier must keep mime as a list even for compressed non-JSONL."""
    entry = registry_class.RegistryEntry(
        identifier="jrid:0082",
        name=[{"@en": "Tldraw v2"}],
    )
    base_obj = registry.BaseCharacteristics(
        valid=True,
        doctype=registry.DOCTYPE_JSON,
        encoding="UTF-8",
        compression=compressionlib.COMPRESSED_GZIP,
    )
    match_obj = registry.build_identifier(entry, base_obj)
    assert isinstance(match_obj.mime, list)
    assert match_obj.mime == [compressionlib.COMPRESSED_GZIP]
    assert output.mimeout([match_obj]) == [
        'application/gzip; charset=UTF-8; doctype="Tldraw v2"; ref=jrid:0082'
    ]
