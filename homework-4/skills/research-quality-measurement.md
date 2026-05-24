---
name: research-quality-measurement
description: Кількісно-якісна шкала для оцінки bug-research-звітів. Використовується Research Verifier-ом при складанні `verified-research.md`.
version: 1.0
---

# Skill: Research Quality Measurement

## Призначення

Дати Research Verifier-у обʼєктивну, повторювану шкалу для оцінки якості звіту Bug Researcher-а (`codebase-research.md`).
Без цієї шкали оцінки субʼєктивні; зі шкалою — два verifier-и однаково оцінять той самий звіт.

## Виміри оцінювання (4 dimensions)

Кожен звіт оцінюється за 4 незалежними вимірами. Кожен — оцінка 0/1/2 балів.

| Вимір | 0 балів | 1 бал | 2 бали |
|-------|---------|-------|--------|
| **A. Reference accuracy** (точність `file:line`) | ≥30% посилань ведуть не туди / на чужий код | 5–30% розбіжностей | 0–5% розбіжностей |
| **B. Snippet fidelity** (відповідність цитат коду) | Цитати вигадані або сильно змінені | Дрібні розбіжності (whitespace/коментарі) | Точна відповідність файлу |
| **C. Coverage** (покриття `bug-context.md`) | Менше 50% заявлених issues розглянуто | 50–99% покрито | 100% issues розглянуто |
| **D. Actionability** (придатність для Planner-а) | Не зрозуміло, що фіксити | Висновки є, але формулювання розмиті | Чітка root cause + локалізація для кожного issue |

**Сума балів → рівень якості:**

| Сума | Рівень | Прохідний? |
|------|--------|------------|
| 7–8  | **Excellent** | ✅ pass |
| 5–6  | **Good**      | ✅ pass |
| 3–4  | **Partial**   | ⚠️ pass з зауваженнями — Planner отримає, але потрібен ручний review |
| 0–2  | **Poor**      | ❌ fail — повторити research |

## Як застосовувати у `verified-research.md`

### 1. Verification Summary
```
- Verification: PASS / FAIL
- Research Quality: <Excellent|Good|Partial|Poor> (<sum>/8)
  - A. Reference accuracy: <0|1|2>
  - B. Snippet fidelity: <0|1|2>
  - C. Coverage: <0|1|2>
  - D. Actionability: <0|1|2>
```

### 2. Research Quality Assessment (розширене обґрунтування)
Окремий розділ, де по кожному виміру:
- наведено **доказ** оцінки (приклади перевірок / контрприклади),
- зазначено, **що саме** Researcher зробив добре / погано,
- дана **порада на майбутнє** (для рівнів Partial/Poor).

## Чекліст роботи Research Verifier-а

- [ ] Прочитати `codebase-research.md` повністю
- [ ] Для кожного `file:line` — відкрити файл, перевірити, що рядок існує і дотичний до бага
- [ ] Для кожного цитованого сніпета — порівняти з реальним кодом (whitespace-tolerant)
- [ ] Звірити список знайдених issues з `bug-context.md`: 100% покриття обовʼязкове для рівня Excellent
- [ ] Перевірити, чи з висновків Researcher-а Planner зможе скласти `implementation-plan.md` без додаткових питань
- [ ] Виставити оцінки 0/1/2 за кожним з 4 вимірів
- [ ] Записати `verified-research.md` за required-секціями нижче

## Required секції у `verified-research.md`

1. **Verification Summary** — pass/fail + Research Quality з підбалами
2. **Verified Claims** — список тверджень Researcher-а зі статусом ✅/⚠️/❌ та коментарем
3. **Discrepancies Found** — розбіжності з фактичним кодом (file, line, що заявлено, що насправді)
4. **Research Quality Assessment** — обґрунтування оцінки за кожним з 4 вимірів
5. **References** — посилання на конкретні файли і номери рядків, які перевірено

## Приклад фрагменту виходу

```markdown
## Verification Summary

- Verification: PASS
- Research Quality: Good (6/8)
  - A. Reference accuracy: 2/2 — усі 5 посилань валідні
  - B. Snippet fidelity: 2/2 — точна відповідність
  - C. Coverage: 1/2 — 2 з 3 issues розглянуто (security-issue не згадано)
  - D. Actionability: 1/2 — root cause описано, але без конкретного fix-направлення

## Discrepancies Found

| File:Line | Researcher Claim | Actual |
|-----------|------------------|--------|
| src/commands.py:67 | "expenses.pop is called with index" | ✅ Confirmed |
| src/commands.py:92 | "missing zero-check" | ⚠️ Confirmed, але формулювання неточне: насправді відсутня перевірка перед `total/count`, а не перед `stats["average"]` |
```

## Антипатерни (так не варто)

- ❌ Виставляти оцінку «на око» без проходу по чеклісту
- ❌ Округлювати вгору (Partial → Good) через симпатію до Researcher-а
- ❌ Засчитувати «верифікацію» без відкриття реальних файлів
- ❌ Пропускати dimension C, якщо `bug-context.md` довгий
