# 01 · What is Provenant, and why? · 是什么、为什么

🟢 _For anyone — no code, no jargon._ · _面向所有人——无代码、无术语。_

[English](#english) · [中文](#中文)

---

<a name="english"></a>

## English

### The problem

Roughly **8 in 10 complex bills contain at least one error** — a charge billed
twice, a fee that shouldn't be there, a line where `quantity × price` simply
doesn't equal the amount. Institutions know this, and they know most people won't
check. Checking is tedious, the line items look like gibberish, and disputing
feels like shouting into a void.

You *could* ask a chatbot. But here's the catch: a language model will happily
tell you "you were overcharged by $612" in a confident voice — and it might be
**completely made up**. For a tool you'd use to dispute real money, "sounds
right" is not good enough. You need **proof**.

### The one big idea

> **Provenant audits your bill and _proves every number_ — and it refuses to bluff.**

It re-reads your bill line by line, re-does the math, checks it against billing
rules, and tells you exactly which charges are wrong and by how much. The
difference from a chatbot is the word **proves**: every dollar figure it shows you
comes with a **click-to-verify receipt** — the exact source line it came from, the
formula that produced it, and a cryptographic signature that the math was actually
*run*, not guessed.

And the crucial part: **the AI is not allowed to do the arithmetic.** A separate,
deterministic calculator does the math; the AI only writes the words. So any number
the system *can't* back with a receipt is shown as a grey **"cannot verify"** chip
— never as a confident fact. It would rather say "I can't prove this" than lie.

### A mental model: a calculator that signs its work

Imagine a calculator that, every time it adds two numbers, stamps the result with
a tamper-proof seal saying "I computed `2 × 90 = 180` from these exact inputs."
Now imagine the AI is standing *next to* that calculator, allowed to describe the
results in plain English — but physically unable to change a single digit, because
every number on screen must carry the calculator's seal.

That's Provenant. A **glass box**: you can see exactly what it did and why, and the
trust comes from cryptography, not from trusting the AI.

### What it is — and isn't

- ✅ A demonstration of **trustworthy agentic AI**: an agent that does real,
  multi-step work and proves its output.
- ✅ Works on any itemized bill (medical, telecom, hotel, invoice…). The flagship
  demo audits a US medical bill.
- ❌ **Not** legal or financial advice — its output is *evidence to review with a
  professional*.
- ❌ **Not** trained on your private data — the public demo uses **synthetic,
  PII-free** bills.
- ❌ **Never** sends anything for you — it drafts a dispute letter and waits for
  your approval.

### Next

→ **[02 · Run it & the guided demo](02-run-and-demo.md)** — see it work in two minutes.

---

<a name="中文"></a>

## 中文

### 问题

约 **80% 的复杂账单至少含一个错误** —— 同一笔费用收两次、不该有的收费、某一行 `数量 × 单价` 根本不等于金额。机构知道这一点，也知道大多数人不会去核对。核对很烦，条目像天书，申诉又像对着空气喊话。

你*可以*去问聊天机器人。但有个坑：大模型会用非常自信的口吻告诉你"你被多收了 $612"—— 而这很可能是**它编的**。对于一个要用来争议真金白银的工具，"听起来对"远远不够。你需要的是**证据**。

### 一个核心思想

> **Provenant 审计你的账单，并为每一个数字给出证明 —— 而且它拒绝糊弄。**

它逐行重读账单、重新算账、对照计费规则，明确告诉你哪几笔收费错了、错了多少。和聊天机器人的区别就在**证明**两个字：它给你看的每一个金额，都附带一张**可点击验证的收据**—— 这个数来自哪一行原始单据、用了什么公式、以及一个证明"算术确实被执行过、而非猜测"的密码学签名。

最关键的一点：**AI 不被允许做算术。** 一个独立的、确定性的计算器负责算账；AI 只负责措辞。所以任何系统*无法*用收据支撑的数字，都会显示成一个灰色的**「无法验证」**标签 —— 绝不会冒充事实。它宁可说"我证明不了这个"，也不撒谎。

### 心智模型：一个会给自己算式盖章的计算器

想象一个计算器：每次它把两个数相加，都会在结果上盖一枚防伪印章，写着"我用这几个确切的输入算出了 `2 × 90 = 180`"。再想象 AI 站在这个计算器*旁边*，可以用大白话描述结果 —— 但**物理上无法改动任何一位数字**，因为屏幕上每个数都必须带着计算器的印章。

这就是 Provenant。一个**玻璃盒**：你能清楚看到它做了什么、为什么这么做，而信任来自密码学，而不是来自"相信 AI"。

### 它是什么 —— 不是什么

- ✅ 一个**可信智能体 AI** 的范例：一个真正做多步工作、并为输出给出证明的 agent。
- ✅ 适用于任何分项账单（医疗、电信、酒店、发票…）。旗舰演示审计的是美国医疗账单。
- ❌ **不是**法律或财务建议 —— 输出是*供你与专业人士复核的证据*。
- ❌ **没有**用你的隐私数据训练 —— 公开演示用的是**合成、无 PII** 的账单。
- ❌ **绝不**替你发送任何东西 —— 它起草争议信，然后等你批准。

### 下一步

→ **[02 · 跑起来 + 演示讲解](02-run-and-demo.md)** —— 两分钟看到它工作。
