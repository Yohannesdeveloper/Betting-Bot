import io
from unittest.mock import AsyncMock, MagicMock
from openpyxl import load_workbook
import pytest

from app.services.broadcast_service import BroadcastService
from app.utils.excel_export import generate_csv_report, generate_excel_report


@pytest.mark.asyncio
async def test_broadcast_prevents_duplicate_and_enforces_opt_out():
    bc_repo = MagicMock()
    user_repo = MagicMock()

    user_1 = {
        "id": "u-1",
        "telegram_user_id": 111,
        "preferred_language": "en",
        "is_subscribed": True,
        "consent_status": "granted",
        "account_status": "active",
    }
    user_2 = {
        "id": "u-2",
        "telegram_user_id": 222,
        "preferred_language": "am",
        "is_subscribed": False,  # Opted out right before send
        "consent_status": "granted",
        "account_status": "active",
    }
    user_repo.list_eligible_broadcast_recipients.return_value = [user_1, user_2]
    user_repo.get_by_id.side_effect = lambda uid: user_1 if uid == "u-1" else user_2

    # u-1 already received this broadcast -> must not send duplicate
    bc_repo.get_broadcast.return_value = {"id": "bc-1", "status": "processing"}
    bc_repo.get_delivery.side_effect = lambda bc_id, uid: {"status": "sent"} if uid == "u-1" else None
    bc_repo.update_broadcast.return_value = {"id": "bc-1", "status": "completed", "sent_count": 1, "failed_count": 0}

    bot = MagicMock()
    bot.send_message = AsyncMock()

    service = BroadcastService(bc_repo, user_repo)
    result = await service.process_broadcast(
        bot,
        {
            "id": "bc-1",
            "content_en": "Hello EN",
            "content_am": "Hello AM",
            "buttons": [],
            "target_audience": {"languages": ["en", "am"], "subscribed_only": True},
        },
    )
    bot.send_message.assert_not_awaited()
    assert result["sent_count"] == 1


def test_excel_and_csv_report_generation():
    headers = ["ID", "Username", "Language"]
    rows = [["1", "alice", "en"], ["2", "abebe", "am"]]
    xlsx_bytes = generate_excel_report(
        title="User Registration Report",
        headers=headers,
        rows=rows,
        summary_stats={"Total Users": 2},
    )
    wb = load_workbook(io.BytesIO(xlsx_bytes))
    assert "Report Data" in wb.sheetnames
    assert "Summary" in wb.sheetnames
    assert wb["Report Data"]["A1"].value == "ID"
    assert wb["Report Data"]["B2"].value == "alice"
    assert wb["Summary"]["B4"].value == 2

    csv_bytes = generate_csv_report(headers=headers, rows=rows)
    csv_text = csv_bytes.decode("utf-8-sig")
    assert "alice" in csv_text
    assert "abebe" in csv_text
