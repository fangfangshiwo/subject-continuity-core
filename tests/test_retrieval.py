"""Offline search checks with fictional records and competing topics."""

from pathlib import Path

import pytest

from subject_continuity.community import CommunityMemoryContext
from subject_continuity.memory import LocalMemoryStore


@pytest.mark.parametrize("use_index", [True, False])
def test_questions_retrieve_confirmed_records_after_reopen(tmp_path: Path, use_index: bool):
    database = tmp_path / "demo.sqlite3"
    with LocalMemoryStore(database) as store:
        store.remember("队员青橙的代号是风筝。", source_id="demo:member")
        store.remember("松木工坊的备用钥匙放在东门。", source_id="demo:key")
        store.remember("松木工坊的课程在周二。", source_id="demo:lesson")
        store.remember("海滩工坊的备用钥匙放在南门。", source_id="demo:other")
        store.remember("Orbit 42 的发车地点是北站。", source_id="demo:trip")
        store.remember("Orbit 24 的发车地点是西站。", source_id="demo:west")
        store.remember("The reading club meets in the tower.", source_id="demo:club")
        store.add_message("first", "user", "月光书屋在码头。")

    queries = {
        "谁是风筝": "member",
        "风筝是谁？": "member",
        "谁才是风筝呀": "member",
        "松木工坊的备用钥匙在哪儿？": "key",
        "备用钥匙，松木工坊的呢？": "key",
        "松木工坊的课程是哪天？": "lesson",
        "你还记得 orbit 42 在哪里发车吗？": "trip",
        "Where does the reading club meet?": "club",
    }
    with LocalMemoryStore(database) as store:
        if not use_index:
            store._fts_enabled = False
        for question, source in queries.items():
            hits = store.search(question, limit=1)
            assert [r.memory.source_id for r in hits] == [f"demo:{source}"], question
        context = CommunityMemoryContext(store, conversation_id="second")
        assert "[demo:member]" in context.context_for("谁是风筝？")
        assert store.search("月光书屋") == []


@pytest.mark.parametrize("use_index", [True, False])
def test_lexical_noise_is_not_evidence(tmp_path: Path, use_index: bool):
    with LocalMemoryStore(tmp_path / "demo.sqlite3") as store:
        store.remember("我的风车和纸筝在窗边。")
        store.remember("The small theater opens at noon.")
        store.remember("你还记得上次的比赛吗？")
        if not use_index:
            store._fts_enabled = False
        for question in ("风筝", "谁是风筝", "你还记得吗", "Where is the orchard?", "%", "_", "？"):
            assert store.search(question) == [], question


def test_search_tracks_edits_and_deletion_without_embeddings(tmp_path: Path):
    with LocalMemoryStore(tmp_path / "demo.sqlite3") as store:
        record = store.remember("灯塔的开放日是周六。", source_id="demo:open")
        assert store.search("请问灯塔哪天开放？")
        store.update(record.memory_id, "钟楼的开放日是周五。")
        assert not store.search("灯塔在哪里？")
        assert store.search("钟楼在哪儿？")[0].memory.source_id == "demo:open"
        store.forget(record.memory_id)
        assert not store.search("钟楼在哪儿？")


@pytest.mark.parametrize("use_index", [True, False])
def test_near_matches_preserve_identifiers_and_qualifiers(tmp_path: Path, use_index: bool):
    with LocalMemoryStore(tmp_path / "demo.sqlite3") as store:
        store.remember("包裹放在 B-12 号仓库。")
        store.remember("编号 142 的包裹已签收。")
        store.remember("星空乐队的演出地点是大剧院。")
        store.remember("白帆乐队的排练日期是周三。")
        if not use_index:
            store._fts_enabled = False
        assert store.search("B-12 号仓库")
        assert not store.search("A-12")
        assert not store.search("C-12 号仓库")
        assert not store.search("42")
        assert not store.search("白帆乐队的演出地点在哪里？")
        assert not store.search("极光乐队")


def test_full_match_survives_candidate_limit(tmp_path: Path):
    with LocalMemoryStore(tmp_path / "demo.sqlite3") as store:
        store.remember("紫杉会议室下个月改造，预约请到一楼服务中心登记。", source_id="demo:full")
        for i in range(60):
            store.remember(f"紫杉会议{i}")
            store.remember(f"红杉会议室{i}")
        for query in ("紫杉会议室", "紫杉会议室在哪里？"):
            assert store.search(query, limit=1)[0].memory.source_id == "demo:full"


def test_identifier_constraints_apply_to_both_rankings(tmp_path: Path):
    class SameVector:
        def embed(self, text: str) -> list[float]:
            return [1.0, 0.0]

    with LocalMemoryStore(tmp_path / "demo.sqlite3", embedder=SameVector()) as store:
        store.remember("Parcel E-10 is on the west shelf.")
        store.remember("Parcel X-10 is on the east shelf.", source_id="demo:east")
        results = store.search("Where is parcel x-10?")
        assert [hit.memory.source_id for hit in results] == ["demo:east"]
        assert results[0].keyword_rank == results[0].vector_rank == 1
        assert not store.search("Where is parcel e-100?")


def test_single_character_and_mixed_punctuation(tmp_path: Path):
    with LocalMemoryStore(tmp_path / "demo.sqlite3") as store:
        store.remember("周二的钢琴谱夹在书里。", source_id="demo:book")
        assert store.search("书在哪？")[0].memory.source_id == "demo:book"
        assert store.search("钢琴谱？")[0].memory.source_id == "demo:book"
        assert not store.search('"%_" OR *')


def test_identifier_is_checked_before_truncating_common_numbers(tmp_path: Path):
    with LocalMemoryStore(tmp_path / "demo.sqlite3") as store:
        store.remember("包裹 A-12 已经到达转运站储存间，等待分拣人员入库。", source_id="demo:box")
        for i in range(100):
            store.remember(f"{i}  B-12 包裹")
        assert store.search("包裹 A-12 在哪？", limit=1)[0].memory.source_id == "demo:box"
