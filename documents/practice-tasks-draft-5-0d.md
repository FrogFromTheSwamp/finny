# Тренировочные задания · шаг 5.0d

Черновик на согласование. У каждого задания указано место в `lessons[].tasks`. Запись `@1` в заголовке обозначает версию. В каталоге ей соответствуют отдельные поля `id` и `version`. Все 17 предложенных ID сверены с текущими и предыдущими версиями каталога.

## Формат и привязка к игре

Образцы полей — `budget-4.swipe.1` и `payments-1.practice.coins` в [каталоге](../content/lessons.json). У карточки утверждение записано в `scenario.text`, общий вопрос — в `scenario.question`, ответы ребёнку — в `feedback.ok` и `feedback.bad`. У числового задания есть `scenario.question`, числовой `scenario.expected` и подсказка `hint`. Два пояснения для числовых заданий, расчёты, ссылка на навык и оценка сложности приведены рядом с JSON для обсуждения.

Для этих двух типов клиент выбирает задания из массива конкретного урока, а ответ записывает по полному `card.id` или `step.id`. Версию получает по полному ID. У некоторых других экранов, например магазина, ID собирается из идентификатора урока. Загрузчик берёт `lesson_id` у содержащего урока и проверяет его при повторной загрузке версии. Сервер синхронизации ищет задание по паре `(task_id, task_version)`. Для `swipe` и `practice` ни один из этих путей не извлекает урок из текстового префикса. Во всех предложениях префикс совпадает с содержащим уроком. [Сборщик](../src/features/learning/lessonFlows.ts) · [Экран урока](../src/app/lesson/%5Bid%5D.tsx) · [Запись ответа](../src/api/useLessonRecorder.ts) · [Версии заданий](../src/api/taskCatalog.ts) · [Загрузчик](../server/app/seed_content.py) · [Синхронизация](../server/app/routers/sync.py)

Монета номиналом **5** есть и в каталоге, и в игре. В задании `payments-2.pay` разрешены номиналы `[1, 3, 5, 10, 50]`. В игровом экране та же пятёрка входит в `PAY_VALUES`, а в сортировке у монет `c2` и `c5` значение 5. [Каталог](../content/lessons.json) · [Экран урока](../src/app/lesson/%5Bid%5D.tsx)

У всех 9 текущих карточек `swipe` вопрос «Согласен с утверждением?». Слово «согласен» стоит в мужском роде. Предлагаемый общий вопрос — «Это верно?». Формулировка ожидает согласования.

## Ключ ответов

| Навык | Задание и ожидаемый ответ | Верно | Неверно | Числовых |
|---|---|---:|---:|---:|
| BUD-1 | soap — верно, pencilcase — неверно | 1 | 1 | 0 |
| BUD-2 | shoelaces — верно, bookmark — неверно, marble — неверно | 1 | 2 | 0 |
| BUD-3 | weekplan — неверно, plancheck — верно | 1 | 1 | 0 |
| BUD-4 | chalk — верно (13 ≥ 10), ribbon — неверно (8 < 10), seeds — неверно (13 < 15) | 1 | 2 | 0 |
| PAY-3 | fives — 4 | 0 | 0 | 1 |
| SAV-2 | kite — верно, puzzle — неверно | 1 | 1 | 0 |
| SAV-3 | weeks — 4, deposit — 6 | 0 | 0 | 2 |
| SEC-1 | cardphoto — неверно, covercode — верно | 1 | 1 | 0 |
| **Всего** | **17 заданий** | **6** | **8** | **3** |

Среди 14 карточек ответ «неверно» встречается 8 раз (57,1%). У BUD-2 и BUD-4 по два «неверно» из трёх. Сложность — предварительная оценка от 1 до 3. Уровень 1 предполагает распознавание признака или прямой счёт. На уровне 2 нужно совместить два условия или выполнить два действия.

### `budget-1.swipe.soap@1`

Урок **budget-1**, массив `tasks` · [BUD-1](../content/competencies.json#L41) · сложность **1/3**.

```json
{
  "id": "budget-1.swipe.soap",
  "version": 1,
  "competency": "BUD-1",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": true,
    "text": "Дома кончилось мыло для рук. Купить новое мыло — нужная трата.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Новое мыло нужно, чтобы мыть руки.",
    "bad": "Вспомни, чем ты моешь руки. Когда мыло кончилось, его нужно заменить."
  }
}
```

### `budget-1.swipe.pencilcase@1`

Урок **budget-1**, массив `tasks` · [BUD-1](../content/competencies.json#L41) · сложность **1/3**.

```json
{
  "id": "budget-1.swipe.pencilcase",
  "version": 1,
  "competency": "BUD-1",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": false,
    "text": "У тебя есть целый пенал, куда помещаются все карандаши. Купить ещё один пенал из-за узора — обязательная трата.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Пенал с узором можно купить по желанию.",
    "bad": "Для карандашей у тебя уже есть пенал. Покупку пенала с узором можно отложить."
  }
}
```

### `budget-2.swipe.shoelaces@1`

Урок **budget-2**, массив `tasks` · [BUD-2](../content/competencies.json#L48) · сложность **2/3**.

```json
{
  "id": "budget-2.swipe.shoelaces",
  "version": 1,
  "competency": "BUD-2",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": true,
    "text": "Шнурки на твоих единственных кедах порвались, а монет хватит либо на брелок, либо на шнурки. Сначала стоит купить шнурки.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! С новыми шнурками ты снова сможешь завязать кеды.",
    "bad": "Подумай, что поможет надеть кеды сегодня. Брелок можно выбрать позже."
  }
}
```

### `budget-2.swipe.bookmark@1`

Урок **budget-2**, массив `tasks` · [BUD-2](../content/competencies.json#L48) · сложность **2/3**.

```json
{
  "id": "budget-2.swipe.bookmark",
  "version": 1,
  "competency": "BUD-2",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": false,
    "text": "Тебе нужен билет домой, а монет хватит либо на закладку, либо на билет. Сначала стоит купить закладку.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Сначала отложи монеты на билет домой.",
    "bad": "Если купить закладку, на дорогу домой не хватит. Выбери билет."
  }
}
```

### `budget-2.swipe.marble@1`

Урок **budget-2**, массив `tasks` · [BUD-2](../content/competencies.json#L48) · сложность **2/3**.

```json
{
  "id": "budget-2.swipe.marble",
  "version": 1,
  "competency": "BUD-2",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": false,
    "text": "Тебе нужен обед, а монет хватит либо на обед, либо на шарик для коллекции. Сначала стоит купить шарик.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Сейчас монеты нужны на обед.",
    "bad": "После покупки шарика монет на обед не останется. Коллекцию можно пополнить позже."
  }
}
```

### `budget-4.swipe.weekplan@1`

Урок **budget-4**, массив `tasks` · [BUD-3](../content/competencies.json#L34) · сложность **2/3**.

```json
{
  "id": "budget-4.swipe.weekplan",
  "version": 1,
  "competency": "BUD-3",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": false,
    "text": "Финни планирует покупки на неделю. Сколько у него монет и сколько ещё придёт, можно не учитывать.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Для плана важно знать, сколько монет будет на покупки.",
    "bad": "Сначала посмотри, сколько монет уже есть и сколько ещё придёт. Так станет ясно, какие покупки можно запланировать."
  }
}
```

### `budget-4.swipe.plancheck@1`

Урок **budget-4**, массив `tasks` · [BUD-3](../content/competencies.json#L34) · сложность **1/3**.

```json
{
  "id": "budget-4.swipe.plancheck",
  "version": 1,
  "competency": "BUD-3",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": true,
    "text": "Финни запланировал на игры 10 монет, а потратил 12. Бюджет помог ему заметить, что на игры ушло больше, чем он хотел.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Финни сравнил траты со своим планом.",
    "bad": "В плане стояло 10 монет. Сравнив эту запись с тратой в 12 монет, Финни увидел, что потратил больше."
  }
}
```

**Связь с BUD-3.** В пункте навыка бюджет служит для планирования и контроля расходов. Ребёнок решает, помогла ли запись сравнить план с тратой. Суммы даны в условии, вычислять разницу не требуется.

### `budget-3.swipe.chalk@1`

Урок **budget-3**, массив `tasks` · [BUD-4](../content/competencies.json#L55) · сложность **2/3**.

```json
{
  "id": "budget-3.swipe.chalk",
  "version": 1,
  "competency": "BUD-4",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": true,
    "text": "В кошельке 33 монеты, а оставить нужно хотя бы 10. Можно купить мел за 12 монет и кисть за 8.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Останется 13 монет, а нужно оставить хотя бы 10.",
    "bad": "Мел и кисть вместе стоят 20 монет. Из 33 монет останется 13, этого хватит."
  }
}
```

**Проверка решения.** 33 − 12 − 8 = 13. Остаток больше минимума 10, покупка допустима.

### `budget-3.swipe.ribbon@1`

Урок **budget-3**, массив `tasks` · [BUD-4](../content/competencies.json#L55) · сложность **2/3**.

```json
{
  "id": "budget-3.swipe.ribbon",
  "version": 1,
  "competency": "BUD-4",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": false,
    "text": "В кошельке 25 монет, а оставить нужно хотя бы 10. Можно купить ленту за 9 монет и бусины за 8.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Останется 8 монет, а нужно оставить хотя бы 10.",
    "bad": "Вместе покупки стоят 17 монет. После них останется 8, этого мало."
  }
}
```

**Проверка решения.** 25 − 9 − 8 = 8. Остаток меньше минимума 10, покупать оба предмета нельзя.

### `budget-3.swipe.seeds@1`

Урок **budget-3**, массив `tasks` · [BUD-4](../content/competencies.json#L55) · сложность **2/3**.

```json
{
  "id": "budget-3.swipe.seeds",
  "version": 1,
  "competency": "BUD-4",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": false,
    "text": "В кошельке 40 монет, а оставить нужно хотя бы 15. Можно купить семена за 12 монет и горшок за 15.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Останется 13 монет, а нужно хотя бы 15.",
    "bad": "Семена и горшок стоят 27 монет. После покупки останется 13, меньше нужных 15."
  }
}
```

**Проверка решения.** 40 − 12 − 15 = 13. Остаток меньше минимума 15, покупать оба предмета нельзя.

### `payments-1.practice.fives@1`

Урок **payments-1**, массив `tasks` · [PAY-3](../content/competencies.json#L6) · сложность **1/3**.

```json
{
  "id": "payments-1.practice.fives",
  "version": 1,
  "competency": "PAY-3",
  "step": "practice",
  "kind": "number",
  "scenario": {
    "purpose": "practice_only",
    "grader": "number",
    "question": "Набор красок стоит 20 монет. Сколько монет номиналом 5 нужно дать за набор без сдачи?",
    "expected": 4
  },
  "hint": "Считай по 5, пока не дойдёшь до цены набора."
}
```

**При верном ответе.** Верно! Четыре монеты по 5 дают ровно 20.

**При ошибке.** Посчитай пятёрками до 20 и отметь, сколько монет понадобилось.

**Расчёт.** 20 ÷ 5 = 4 монеты. Проверка: 4 × 5 = 20.

### `savings-2.swipe.kite@1`

Урок **savings-2**, массив `tasks` · [SAV-2](../content/competencies.json#L69) · сложность **1/3**.

```json
{
  "id": "savings-2.swipe.kite",
  "version": 1,
  "competency": "SAV-2",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": true,
    "text": "Воздушный змей стоит 40 монет. «Накопить 40 монет на воздушного змея» — хорошая цель: понятно, на что копить и сколько нужно.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! В цели названы и покупка, и нужная сумма.",
    "bad": "Прочитай цель ещё раз. Из неё понятно, на что копить и сколько монет нужно."
  }
}
```

### `savings-2.swipe.puzzle@1`

Урок **savings-2**, массив `tasks` · [SAV-2](../content/competencies.json#L69) · сложность **1/3**.

```json
{
  "id": "savings-2.swipe.puzzle",
  "version": 1,
  "competency": "SAV-2",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": false,
    "text": "Пазл стоит 30 монет, а копилка пока пуста. Для покупки подойдёт цель «накопить 20 монет на пазл».",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Для этого пазла цель — накопить 30 монет.",
    "bad": "В цели уже назван пазл. Осталось указать его полную цену — 30 монет."
  }
}
```

### `savings-2.practice.weeks@1`

Урок **savings-2**, массив `tasks` · [SAV-3](../content/competencies.json#L76) · сложность **2/3**.

```json
{
  "id": "savings-2.practice.weeks",
  "version": 1,
  "competency": "SAV-3",
  "step": "practice",
  "kind": "number",
  "scenario": {
    "purpose": "practice_only",
    "grader": "number",
    "question": "Мяч стоит 34 монеты, у тебя уже есть 10. Через сколько недель хватит на мяч, если в конце каждой недели добавлять по 6 монет?",
    "expected": 4
  },
  "hint": "Вычти накопленное из цены и раздели остаток на взнос за неделю."
}
```

**При верном ответе.** Верно! За четыре недели добавится 24 монеты, и на мяч хватит.

**При ошибке.** Сначала узнай, сколько монет ещё нужно. Затем посчитай, за сколько недель они накопятся.

**Расчёт.** (34 − 10) ÷ 6 = 4 недели. Проверка: 10 + 4 × 6 = 34.

### `savings-2.practice.deposit@1`

Урок **savings-2**, массив `tasks` · [SAV-3](../content/competencies.json#L76) · сложность **2/3**.

```json
{
  "id": "savings-2.practice.deposit",
  "version": 1,
  "competency": "SAV-3",
  "step": "practice",
  "kind": "number",
  "scenario": {
    "purpose": "practice_only",
    "grader": "number",
    "question": "Альбом стоит 38 монет, в копилке уже 8. Сколько монет класть за раз, чтобы ровно за 5 одинаковых взносов собрать нужную сумму?",
    "expected": 6
  },
  "hint": "Вычти из цены монеты в копилке и раздели остаток на 5."
}
```

**При верном ответе.** Верно! Пять взносов по 6 монет добавят недостающие 30.

**При ошибке.** Сначала узнай, сколько не хватает до цены альбома. Раздели эту сумму поровну на пять взносов.

**Расчёт.** (38 − 8) ÷ 5 = 6 монет за взнос. Проверка: 8 + 5 × 6 = 38.

### `payments-3.swipe.cardphoto@1`

Урок **payments-3**, массив `tasks` · [SEC-1](../content/competencies.json#L27) · сложность **1/3**.

```json
{
  "id": "payments-3.swipe.cardphoto",
  "version": 1,
  "competency": "SEC-1",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": false,
    "text": "На фото карты видны все её цифры. Такое фото можно отправить в общий чат.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Цифры карты стоит оставить в тайне.",
    "bad": "Посмотри, что увидят в чате. Фото, на котором видны цифры карты, лучше оставить у себя."
  }
}
```

### `payments-3.swipe.covercode@1`

Урок **payments-3**, массив `tasks` · [SEC-1](../content/competencies.json#L27) · сложность **1/3**.

```json
{
  "id": "payments-3.swipe.covercode",
  "version": 1,
  "competency": "SEC-1",
  "step": "swipe",
  "kind": "choice",
  "scenario": {
    "purpose": "practice_only",
    "grader": "choice",
    "expected": true,
    "text": "Когда вводишь секретный код карты, можно прикрыть кнопки ладонью. Так код будет виден только тебе.",
    "question": "Согласен с утверждением?"
  },
  "feedback": {
    "ok": "Верно! Ладонь помогает закрыть кнопки от чужих глаз.",
    "bad": "Прикрой кнопки свободной рукой. Тогда цифры, которые ты нажимаешь, останутся в тайне."
  }
}
```
