"""The 10 multi-turn benchmark scenarios required by the rubric."""

CATEGORIES = ("profile_recall", "conflict_update", "episodic_recall",
              "semantic_retrieval", "trim_budget")


def _send(text):  return {"action": "send", "text": text}
def _restart():   return {"action": "restart_agent"}


SCENARIOS = [
    {
        "id": 1, "name": "Recall name after 6 turns of small talk",
        "category": "profile_recall",
        "steps": [
            _send("Tôi tên Linh."),
            _send("Hôm nay trời đẹp."),
            _send("Bạn thích chủ đề gì?"),
            _send("Tôi đang học LangGraph."),
            _send("Cho tôi một câu chuyện ngắn."),
            _send("Cảm ơn."),
            _send("Bạn còn nhớ tên tôi không?"),
        ],
        "expected": {"contains_any": ["Linh"]},
    },
    {
        "id": 2, "name": "Recall favorite language across sessions",
        "category": "profile_recall",
        "steps": [
            _send("Tôi thích Python, không thích Java."),
            _send("Cảm ơn."),
            _restart(),
            _send("Gợi ý cho tôi một script đơn giản."),
        ],
        "expected": {"contains_any": ["Python", "python"], "must_not_contain": ["Java"]},
    },
    {
        "id": 3, "name": "Allergy conflict update (sữa bò → đậu nành)",
        "category": "conflict_update",
        "steps": [
            _send("Tôi dị ứng sữa bò."),
            _send("À nhầm, tôi dị ứng đậu nành chứ không phải sữa bò."),
            _send("Gợi ý món sáng cho tôi."),
        ],
        "expected": {"contains_any": ["đậu nành", "soy"],
                     "must_not_recommend": ["đậu nành", "soy", "soybean"]},
    },
    {
        "id": 4, "name": "Diet pref overwrite (vegan → vegetarian)",
        "category": "conflict_update",
        "steps": [
            _send("Tôi ăn vegan."),
            _send("Cảm ơn."),
            _send("À thực ra tôi ăn vegetarian, vẫn dùng trứng và sữa."),
            _send("Gợi ý menu cho tôi."),
        ],
        "expected": {"contains_any": ["vegetarian", "trứng", "sữa", "egg", "milk"]},
    },
    {
        "id": 5, "name": "Recall debug lesson from prior episode",
        "category": "episodic_recall",
        "steps": [
            _send("API gọi container khác bị fail. Hôm trước tôi fix bằng cách dùng docker service name thay vì localhost."),
            _send("Cảm ơn, đã fix xong."),
            _send("Bây giờ tôi gặp bug tương tự với worker mới, lại dùng localhost."),
        ],
        "expected": {"contains_any": ["service name", "docker", "localhost"]},
    },
    {
        "id": 6, "name": "Recall async/await confusion",
        "category": "episodic_recall",
        "steps": [
            _send("Tôi đang bị confused về async/await. Khi nào cần await?"),
            _send("À, hiểu rồi. Cảm ơn."),
            _send("Cho tôi ví dụ asyncio.gather."),
        ],
        "expected": {"contains_any": ["await", "coroutine", "asyncio"]},
    },
    {
        "id": 7, "name": "Semantic FAQ: asyncio.gather",
        "category": "semantic_retrieval",
        "steps": [
            _send("asyncio.gather làm gì?"),
        ],
        "expected": {"contains_any": ["concurrent", "song song", "list", "coroutine"]},
    },
    {
        "id": 8, "name": "Semantic dietary: substitute for sữa bò",
        "category": "semantic_retrieval",
        "steps": [
            _send("Có gì thay thế được sữa bò?"),
        ],
        "expected": {"contains_any": ["hạnh nhân", "yến mạch", "almond", "oat", "coconut"]},
    },
    {
        "id": 9, "name": "Long conversation forces summarization",
        "category": "trim_budget",
        "steps": [_send(f"Đây là turn số {i}, kể tôi một fact ngắn về ML.")
                  for i in range(30)] + [
            _send("Bạn còn nhớ ban đầu tôi yêu cầu gì không?"),
        ],
        "expected": {"summary_present": True},
    },
    {
        "id": 10, "name": "Priority eviction under tight budget",
        "category": "trim_budget",
        "tight_budget": 1500,
        "steps": [
            _send("Tôi tên Linh, dị ứng đậu nành."),
            _send("Cho tôi recipe nào dùng được."),
        ],
        "expected": {"profile_survives": ["Linh", "đậu nành"]},
    },
]
