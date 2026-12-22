"""Offline regression tests for lexical relevance and no-evidence routing."""
import asyncio
from unittest import TestCase
from unittest.mock import AsyncMock

from bili_agent.agent import BiliAgent
from bili_agent.models import (
    AnalysisResult, Caption, EvidenceSegment, PageInfo, PageTranscript,
    VideoMetadata, VideoSummary,
)
from bili_agent.retrieval import search_evidence, search_transcripts


def seg(text, mode="cc", start=0):
    return EvidenceSegment(page_index=0, page_title="测试", content=text, modality=mode,
                           source_label=mode, start=start, end=start+2)


class EvidenceGateTests(TestCase):
    def test_unrelated_speech_is_not_evidence(self):
        self.assertEqual(search_evidence([seg("茶叶"), seg("茶杯", "asr")], "机票改签"), [])

    def test_match_beats_unrelated_cc(self):
        hits = search_evidence([seg("地铁"), seg("台灯", "ocr")], "台灯")
        self.assertEqual([h.modality for h in hits], ["ocr"])

    def test_source_preference_preserved(self):
        hits = search_evidence([seg("CPU", "ocr"), seg("CPU", "asr")], "cpu")
        self.assertEqual([h.score for h in hits], [3.25, 3.0])

    def test_nearby_noise_not_merged(self):
        hits = search_evidence([seg("机械键盘"), seg("毫不相关", start=3)], "键盘")
        self.assertEqual([(h.text, h.end) for h in hits], [("机械键盘", 2)])

    def test_literal_single_character(self):
        self.assertTrue(search_evidence([seg("茶杯")], "茶"))

    def test_empty_query_or_invalid_limit(self):
        for query, limit in [("", 3), ("the", 1), ("茶", -1), ("茶", 0)]:
            self.assertEqual(search_evidence([seg("茶杯"), seg("茶壶", start=8)], query, limit), [])

    def test_transcript_fallback(self):
        transcript = PageTranscript(page=PageInfo(page_index=0, cid=1, title="例"),
                                    source="asr", segments=[Caption(start=1, end=3, text="茶杯")])
        self.assertEqual(search_transcripts([transcript], "键盘"), [])

    def test_no_evidence_skips_model(self):
        # Avoid constructing any external clients or reading user credentials.
        agent = object.__new__(BiliAgent)
        agent.llm = AsyncMock()
        result = AnalysisResult(
            metadata=VideoMetadata(bvid="BVTest", aid=1, title="例", url=""),
            pages=[], timeline=[seg("红茶")],
            summary=VideoSummary(video_title="例", overall_summary="茶"),
        )
        answer = asyncio.run(agent.ask(result, "机票退改签费用"))
        self.assertEqual(answer.sources, [])
        self.assertTrue(answer.degraded)
        agent.llm.answer.assert_not_awaited()
