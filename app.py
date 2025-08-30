from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import re
import datetime

app = Flask(__name__)

# טבלה של נומינישנים לפי תאריך
nominations = {}

# לשמור בקשות איזון עד שתגיע תשובה מהספק
pending_requests = {}

SUPPLIER_NUMBER = "whatsapp:+972XXXXXXXXX"  # כאן תשנה למספר של הספק שלך

@app.route("/whatsapp", methods=["POST"])
def whatsapp_webhook():
    incoming_msg = request.values.get('Body', '').strip()
    from_number = request.values.get('From')
    resp = MessagingResponse()
    msg = resp.message()

    # פקודה להזנת נומינישן
    if incoming_msg.lower().startswith("נומינישן"):
        try:
            _, date_str, value_str = incoming_msg.split()
            date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
            value = int(value_str)
            nominations[date] = value
            msg.body(f"✅ נומינישן ליום {date} נשמר: {value}")
        except:
            msg.body("פורמט שגוי. דוגמה: נומינישן 2025-09-01 60000")
        return str(resp)

    # פקודה להצגת נומינישנים
    if incoming_msg == "נומינישנים":
        if not nominations:
            msg.body("אין נומינישנים שמורים.")
        else:
            text = "📅 נומינישנים:\n"
            for d, v in nominations.items():
                text += f"{d}: {v}\n"
            msg.body(text)
        return str(resp)

    # פקודה לאיזון
    if incoming_msg.startswith("איזון"):
        try:
            _, rate_str = incoming_msg.split()
            rate = int(rate_str)

            now = datetime.datetime.now()
            hour_rounded = now.replace(minute=0, second=0, microsecond=0)
            request_time = hour_rounded.strftime("%H:%M")
            date_str = now.strftime("%d/%m/%y")

            # שומרים את הבקשה
            pending_requests[from_number] = {"rate": rate, "hour": hour_rounded}

            # שליחת בקשה לספק (כאן בפועל Twilio יפנה החוצה)
            supplier_msg = f"""אפשר בבקשה גז מצטבר של 
ICL
ושל
Sdom2ל
עד שעה {request_time}
{date_str}"""
            msg.body("📨 נשלחה בקשה לספק. ממתין לתשובה...")
            # בפועל: שליחת supplier_msg ל-SUPPLIER_NUMBER עם Twilio API

        except:
            msg.body("שגיאה בפורמט. דוגמה: איזון 3200")
        return str(resp)

    # קליטת תשובת ספק (שני מספרים בהודעה)
    if from_number == SUPPLIER_NUMBER:
        numbers = re.findall(r"\d+", incoming_msg)
        if len(numbers) == 2:
            actual = int(numbers[0]) + int(numbers[1])

            # לוקחים את הבקשה האחרונה
            if pending_requests:
                user_number, req = pending_requests.popitem()
                rate = req["rate"]
                hour = req["hour"]

                hours_left = (datetime.datetime.combine(hour.date() + datetime.timedelta(days=1),
                                                        datetime.time(6,0)) - hour).seconds // 3600
                forecast = rate * hours_left
                total = actual + forecast

                nom = nominations.get(hour.date(), None)
                if nom:
                    deviation = ((total / nom) - 1) * 100
                    deviation_str = f"{deviation:.1f}%"
                else:
                    deviation_str = "אין נומינישן ליום"

                report = f"""📊 דוח איזון – {hour.strftime('%H:%M')}
צריכה בפועל: {actual:,}
צריכה רגעית: {rate:,}
תחזית עד 06:00: {forecast:,}
צריכה כוללת משוערת: {total:,}
נומינישן: {nom if nom else '---'}
סטייה: {deviation_str}"""

                resp.message(report).to(user_number)
            else:
                msg.body("התקבלה תשובה מספק, אבל לא נמצאה בקשת איזון פתוחה.")
        else:
            msg.body("לא הצלחתי לזהות 2 מספרים בתשובת הספק.")
        return str(resp)

    # ברירת מחדל
    msg.body("פקודות זמינות: נומינישן YYYY-MM-DD VALUE | נומינישנים | איזון VALUE")
    return str(resp)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
