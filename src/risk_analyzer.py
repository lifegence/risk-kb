#!/usr/bin/env python3
import os
import sys
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Set
from collections import defaultdict
import logging
from tqdm import tqdm

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RiskAnalyzer:
    def __init__(self, extracted_dir: str = "data/extracted", output_dir: str = "data/analyzed"):
        self.extracted_dir = Path(extracted_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Risk patterns and keywords
        self.risk_patterns = {
            "財務不正": ["架空", "循環取引", "売上", "粉飾", "会計", "決算", "利益", "損失", "簿外"],
            "品質不正": ["品質", "検査", "データ改ざん", "偽装", "基準", "試験", "性能", "不良"],
            "法令違反": ["法令", "規制", "許可", "届出", "違反", "コンプライアンス", "行政"],
            "労務問題": ["労働", "残業", "ハラスメント", "パワハラ", "セクハラ", "労災", "過労"],
            "情報漏洩": ["情報", "個人情報", "機密", "漏洩", "流出", "不正アクセス", "セキュリティ"],
            "利益相反": ["利益相反", "関連当事者", "取引", "便宜", "癒着", "談合"],
            "ガバナンス不全": ["ガバナンス", "内部統制", "監査", "取締役", "監督", "牽制"]
        }

        self.trigger_keywords = [
            "不正", "改ざん", "隠蔽", "虚偽", "架空", "水増し", "過大", "過少",
            "操作", "調整", "付替え", "先送り", "繰延", "前倒し", "飛ばし",
            "迂回", "偽装", "仮装", "隠匿", "破棄", "改変", "削除", "無断"
        ]

        self.cause_patterns = {
            "KPI設計歪み": ["目標", "ノルマ", "KPI", "評価", "インセンティブ", "成果主義"],
            "経営圧力": ["経営", "業績", "予算", "達成", "プレッシャー", "圧力"],
            "組織文化問題": ["風土", "文化", "慣習", "前例", "暗黙", "なあなあ"],
            "心理的安全性欠如": ["恐怖", "萎縮", "報復", "不利益", "左遷", "降格"],
            "内部統制不備": ["統制", "チェック", "承認", "決裁", "規程", "ルール"],
            "監査独立性欠如": ["独立性", "形骸化", "お手盛り", "馴れ合い", "癒着"]
        }

    def analyze_file(self, file_path: Path) -> Dict:
        """Analyze a single extracted JSON file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        risks = []

        # Extract text sections
        key_sections = data.get("key_sections", {})

        # Analyze cause sections
        for cause_text in key_sections.get("cause_analysis", []):
            risk_items = self._extract_risks_from_text(cause_text)
            risks.extend(risk_items)

        # Analyze problem sections
        for problem_text in key_sections.get("problems", []):
            risk_items = self._extract_risks_from_text(problem_text)
            risks.extend(risk_items)

        # Analyze countermeasure sections for additional insights
        countermeasures = []
        for cm_text in key_sections.get("countermeasures", []):
            cm_items = self._extract_countermeasures(cm_text)
            countermeasures.extend(cm_items)

        return {
            "source_file": str(file_path),
            "risks": risks,
            "countermeasures": countermeasures,
            "total_risks": len(risks)
        }

    def _extract_risks_from_text(self, text: str) -> List[Dict]:
        """Extract risk elements from text"""
        risks = []

        # Identify risk category
        categories = []
        for category, keywords in self.risk_patterns.items():
            if any(kw in text for kw in keywords):
                categories.append(category)

        if not categories:
            categories = ["その他"]

        # Extract triggers
        triggers = []
        for trigger in self.trigger_keywords:
            if trigger in text:
                triggers.append(trigger)

        # Extract root causes
        root_causes = []
        for cause_type, keywords in self.cause_patterns.items():
            if any(kw in text for kw in keywords):
                root_causes.append(cause_type)

        # Extract early signals
        early_signals = []
        signal_patterns = ["圧力", "未達", "異常", "増加", "減少", "遅延", "不自然"]
        for signal in signal_patterns:
            if signal in text:
                # Extract context around signal
                idx = text.find(signal)
                context = text[max(0, idx-20):min(len(text), idx+30)]
                early_signals.append(context.strip())

        if triggers or root_causes:
            risk = {
                "categories": categories,
                "triggers": triggers,
                "root_causes": root_causes,
                "early_signals": early_signals[:3],  # Limit to 3
                "text_snippet": text[:200] if len(text) > 200 else text
            }
            risks.append(risk)

        return risks

    def _extract_countermeasures(self, text: str) -> List[str]:
        """Extract countermeasure patterns"""
        countermeasures = []

        cm_keywords = [
            "強化", "改善", "見直し", "導入", "設置", "確立",
            "徹底", "充実", "拡充", "整備", "構築", "実施"
        ]

        for keyword in cm_keywords:
            if keyword in text:
                # Extract sentence containing keyword
                sentences = text.split("。")
                for sentence in sentences:
                    if keyword in sentence:
                        countermeasures.append(sentence.strip())
                        break

        return countermeasures[:5]  # Limit to 5

    def process_all(self):
        """Process all extracted files"""
        json_files = list(self.extracted_dir.glob("*_extracted.json"))

        if not json_files:
            logger.warning("No extracted JSON files found")
            return

        logger.info(f"Processing {len(json_files)} files")

        all_results = []
        for json_file in tqdm(json_files, desc="Analyzing files"):
            result = self.analyze_file(json_file)
            all_results.append(result)

        # Aggregate results
        self._aggregate_and_save(all_results)

    def _aggregate_and_save(self, results: List[Dict]):
        """Aggregate and save analysis results"""

        # Collect all risks
        all_risks = []
        all_countermeasures = []

        for result in results:
            all_risks.extend(result["risks"])
            all_countermeasures.extend(result["countermeasures"])

        # Aggregate by category
        category_stats = defaultdict(int)
        trigger_stats = defaultdict(int)
        cause_stats = defaultdict(int)

        for risk in all_risks:
            for cat in risk["categories"]:
                category_stats[cat] += 1
            for trigger in risk["triggers"]:
                trigger_stats[trigger] += 1
            for cause in risk["root_causes"]:
                cause_stats[cause] += 1

        # Save aggregated results
        output_file = self.output_dir / "risk_analysis_summary.json"
        summary = {
            "total_files_processed": len(results),
            "total_risks_identified": len(all_risks),
            "total_countermeasures": len(all_countermeasures),
            "category_distribution": dict(category_stats),
            "top_triggers": dict(sorted(trigger_stats.items(), key=lambda x: x[1], reverse=True)[:10]),
            "top_root_causes": dict(sorted(cause_stats.items(), key=lambda x: x[1], reverse=True)[:10]),
            "sample_risks": all_risks[:10],
            "sample_countermeasures": list(set(all_countermeasures))[:10]
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        logger.info(f"Analysis complete. Results saved to {output_file}")

        # Save detailed risks for next processing step
        detailed_file = self.output_dir / "detailed_risks.json"
        with open(detailed_file, 'w', encoding='utf-8') as f:
            json.dump(all_risks, f, ensure_ascii=False, indent=2)

        logger.info(f"Detailed risks saved to {detailed_file}")


if __name__ == "__main__":
    analyzer = RiskAnalyzer()
    analyzer.process_all()