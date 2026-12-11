# 元审计（对齐 garden-meta-audit K4 规则）

- FCF 声明：25 条，全部通过 schema 校验；证据 sha256 均为 64hex：True
- verdict 分布：{'通过': 17, '未通过': 6, '受阻': 2}
- null-record 登记：4 条（均通过 NR v1 schema）
- 台账 verdict 五态合规：True
- 垃圾文件(__pycache__/.pyc)：33

> 说明：官方 K4 调度器面向 garden-* 仓布局；本仓按同一规则做只读自查，公开报告不改仓。