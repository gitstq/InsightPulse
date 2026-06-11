"""
NLP 分析模块

提供中文关键词提取、情感分析、文本摘要等功能。
纯 Python 实现，零外部依赖。
"""

import re
import math
from collections import Counter, defaultdict


class TextAnalyzer:
    """文本分析器"""

    def __init__(self):
        self._stop_words = self._load_stop_words()
        self._positive_words = self._load_positive_words()
        self._negative_words = self._load_negative_words()

    def extract_keywords(self, text: str, top_n: int = 10) -> list:
        """从文本中提取关键词（基于TF-IDF简化版）"""
        if not text:
            return []

        # 分词（中文按字/词切分，英文按空格）
        tokens = self._tokenize(text)

        # 过滤停用词和短词
        filtered = [t for t in tokens if len(t) >= 2 and t not in self._stop_words]

        if not filtered:
            return []

        # TF 计算
        tf = Counter(filtered)
        total = len(filtered)

        # 简单的关键词提取：按频率+长度加权
        scored = {}
        for word, count in tf.items():
            # 频率分数
            freq_score = count / total
            # 长度加权（中文长词更有意义）
            length_score = min(len(word) / 4, 1.0)
            # 位置加权（出现在前面的词更重要）
            first_pos = filtered.index(word) / max(len(filtered), 1)
            position_score = 1 - first_pos

            scored[word] = freq_score * 0.5 + length_score * 0.3 + position_score * 0.2

        # 排序返回
        sorted_keywords = sorted(scored.items(), key=lambda x: x[1], reverse=True)
        return [kw for kw, score in sorted_keywords[:top_n]]

    def analyze_sentiment(self, text: str) -> str:
        """分析文本情感（简化版）"""
        if not text:
            return "neutral"

        tokens = self._tokenize(text.lower())
        positive_count = sum(1 for t in tokens if t in self._positive_words)
        negative_count = sum(1 for t in tokens if t in self._negative_words)

        total = positive_count + negative_count
        if total == 0:
            return "neutral"

        ratio = positive_count / total
        if ratio > 0.6:
            return "positive"
        elif ratio < 0.4:
            return "negative"
        elif positive_count > 0 and negative_count > 0:
            return "mixed"
        else:
            return "neutral"

    def summarize(self, text: str, max_sentences: int = 3) -> str:
        """生成文本摘要（提取式）"""
        if not text:
            return ""

        # 分句
        sentences = re.split(r'[。！？\n.!?]', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

        if len(sentences) <= max_sentences:
            return "。".join(sentences)

        # 按句子重要性排序
        scored = []
        keywords = set(self.extract_keywords(text, top_n=20))

        for i, sentence in enumerate(sentences):
            score = 0.0
            # 关键词覆盖率
            sent_tokens = set(self._tokenize(sentence))
            keyword_coverage = len(sent_tokens & keywords) / max(len(keywords), 1)
            score += keyword_coverage * 0.5

            # 位置加权
            position_score = 1 - (i / len(sentences))
            score += position_score * 0.2

            # 长度加权（适中的长度更好）
            length = len(sentence)
            if 20 <= length <= 200:
                score += 0.3

            scored.append((sentence, score))

        # 选择最重要的句子
        scored.sort(key=lambda x: x[1], reverse=True)
        selected = sorted(scored[:max_sentences], key=lambda x: sentences.index(x[0]))

        return "。".join(s[0] for s in selected)

    def detect_language(self, text: str) -> str:
        """检测文本语言"""
        if not text:
            return "unknown"

        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        total_chars = len(re.findall(r'\w', text))

        if total_chars == 0:
            return "unknown"

        chinese_ratio = chinese_chars / total_chars
        if chinese_ratio > 0.3:
            return "zh"
        return "en"

    def _tokenize(self, text: str) -> list:
        """简单分词（中文按2-4字切分，英文按空格）"""
        tokens = []

        # 提取中文词（2-4字组合）
        chinese_text = re.findall(r'[\u4e00-\u9fff]+', text)
        for segment in chinese_text:
            if len(segment) <= 4:
                tokens.append(segment)
            else:
                # 滑动窗口切分
                for n in range(2, min(5, len(segment) + 1)):
                    for i in range(len(segment) - n + 1):
                        tokens.append(segment[i:i + n])

        # 提取英文词
        english_words = re.findall(r'[a-zA-Z][a-zA-Z0-9_-]*', text)
        tokens.extend(w.lower() for w in english_words if len(w) >= 2)

        # 提取数字
        numbers = re.findall(r'\d+\.?\d*', text)
        tokens.extend(numbers)

        return tokens

    def _load_stop_words(self) -> set:
        """加载停用词表"""
        return {
            # 中文停用词
            "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一",
            "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有",
            "看", "好", "自己", "这", "他", "她", "它", "们", "那", "些", "什么", "怎么",
            "如何", "为什么", "可以", "能", "这个", "那个", "但是", "而且", "或者",
            "因为", "所以", "如果", "虽然", "但是", "已经", "正在", "将", "被", "把",
            "从", "对", "与", "及", "等", "之", "中", "为", "以", "其", "或", "但",
            "让", "被", "比", "向", "给", "还", "又", "再", "更", "最", "只", "才",
            "而", "且", "则", "虽", "然", "若", "如", "于", "至", "当", "后", "前",
            "时", "里", "来", "过", "下", "出", "用", "可", "所", "每", "各", "该",
            "此", "这些", "那些", "其中", "之后", "之前", "同时", "另外", "此外",
            # 英文停用词
            "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
            "have", "has", "had", "do", "does", "did", "will", "would", "could",
            "should", "may", "might", "shall", "can", "need", "dare", "ought",
            "used", "to", "of", "in", "for", "on", "with", "at", "by", "from",
            "as", "into", "through", "during", "before", "after", "above", "below",
            "between", "out", "off", "over", "under", "again", "further", "then",
            "once", "here", "there", "when", "where", "why", "how", "all", "both",
            "each", "few", "more", "most", "other", "some", "such", "no", "nor",
            "not", "only", "own", "same", "so", "than", "too", "very", "just",
            "because", "but", "and", "or", "if", "while", "about", "this", "that",
            "these", "those", "i", "me", "my", "we", "our", "you", "your", "he",
            "him", "his", "she", "her", "it", "its", "they", "them", "their",
            "what", "which", "who", "whom", "whose",
        }

    def _load_positive_words(self) -> set:
        """加载正面情感词"""
        return {
            # 中文正面词
            "好", "棒", "优秀", "出色", "精彩", "完美", "不错", "厉害", "牛", "强",
            "喜欢", "爱", "推荐", "支持", "赞同", "认可", "满意", "开心", "高兴", "快乐",
            "成功", "胜利", "突破", "创新", "进步", "发展", "增长", "提升", "改善", "优化",
            "优质", "高效", "便捷", "实用", "强大", "稳定", "可靠", "安全", "智能", "先进",
            "好评", "点赞", "赞", "牛", "厉害", "太好了", "不错", "很好", "非常好",
            "值得", "推荐", "必须", "应该", "最佳", "最好", "一流", "顶级", "领先",
            # 英文正面词
            "good", "great", "excellent", "amazing", "wonderful", "fantastic",
            "awesome", "love", "like", "recommend", "best", "perfect", "beautiful",
            "helpful", "useful", "powerful", "efficient", "reliable", "innovative",
            "impressive", "outstanding", "brilliant", "superb", "remarkable",
        }

    def _load_negative_words(self) -> set:
        """加载负面情感词"""
        return {
            # 中文负面词
            "差", "烂", "坏", "糟", "糟糕", "垃圾", "废物", "失败", "问题", "bug",
            "不好", "不行", "差劲", "失望", "讨厌", "恶心", "难受", "痛苦", "悲伤",
            "错误", "缺陷", "漏洞", "风险", "威胁", "危机", "下降", "衰退", "损失",
            "崩溃", "卡顿", "慢", "难用", "复杂", "麻烦", "困难", "不稳定", "不安全",
            "差评", "吐槽", "批评", "反对", "质疑", "担心", "焦虑", "不满", "愤怒",
            "可怕", "恐怖", "危险", "严重", "恶劣", "低劣", "过时", "落后",
            # 英文负面词
            "bad", "terrible", "awful", "horrible", "worst", "poor", "hate",
            "dislike", "fail", "failure", "bug", "error", "problem", "issue",
            "crash", "slow", "broken", "useless", "waste", "disappointing",
            "frustrating", "annoying", "painful", "difficult", "complex",
            "unstable", "insecure", "outdated", "deprecated",
        }
