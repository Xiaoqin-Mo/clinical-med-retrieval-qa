"""临床医学知识智能检索与辅助问答系统评测工具（ADR-011）。

指标定义位于 :mod:`indexa_eval.metrics`；语料与金标准模型位于
:mod:`indexa_eval.gold`；带种子的合成生成器位于 :mod:`indexa_eval.synthetic`。

本包可以导入产品。产品绝不能导入本包——若违反，`tests/test_eval_isolation.py`
中的架构测试会让构建失败。
"""

__version__ = "0.0.0"
