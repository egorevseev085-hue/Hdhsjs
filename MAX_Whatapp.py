import json, time, urllib.request
from datetime import datetime, timedelta

class Bot:
    def __init__(self, token):
        self.token = token
        self.url = f"https://api.telegram.org/bot{token}/"
        self.users = {}
        self.nums_wa = {}
        self.nums_max = {}
    
    def req(self, m, d=None):
        try:
            url = self.url + m
            if d:
                r = urllib.request.Request(url, data=json.dumps(d).encode())
                r.add_header('Content-Type', 'application/json')
                return json.loads(urllib.request.urlopen(r).read().decode())
            else:
                return json.loads(urllib.request.urlopen(url).read().decode())
        except:
            return None
    
    def send(self, cid, text, btns=None):
        d = {"chat_id": cid, "text": text}
        if btns: d["reply_markup"] = {"inline_keyboard": btns}
        return self.req("sendMessage", d)
    
    def get_time(self):
        return (datetime.utcnow() + timedelta(hours=3)).strftime('%H:%M')
    
    def msg(self, m):
        cid = m["chat"]["id"]
        txt = m.get("text", "").strip()
        
        if txt == "/start":
            self.send(cid, "CRS", 
                     [[{"text": "📱 Сдать номер", "callback_data": "seller"}],
                      [{"text": "👤 Покупатель", "callback_data": "buyer"}]])
            self.users[cid] = {"role": "", "state": ""}
            return
        
        u = self.users.get(cid, {})
        r = u.get("role")
        s = u.get("state")
        
        if s == "wait_code":
            if txt == "lolpop":
                self.users[cid] = {"role": "buyer", "state": "choose"}
                self.send(cid, "✅ Покупатель",
                         [[{"text": "📲 WhatsApp", "callback_data": "buyer_wa"}],
                          [{"text": "👑 MAX", "callback_data": "buyer_max"}]])
            else:
                self.send(cid, "❌ Неверно")
            return
        
        if r == "seller" and s == "add_wa":
            self.add_num(cid, txt, "WA")
        elif r == "seller" and s == "add_max":
            self.add_num(cid, txt, "MAX")
        elif r == "seller" and s == "wait_max":
            self.send_code(cid, txt, "MAX")
        elif r == "buyer" and s == "find_max":
            self.find_num(cid, txt, "MAX")
        
        elif "photo" in m and r == "buyer" and u.get("service") == "WA":
            self.handle_wa_screenshot(cid, m)
    
    def cb(self, c):
        cid = c["message"]["chat"]["id"]
        d = c["data"]
        
        if d == "seller":
            self.users[cid] = {"role": "seller", "state": "choose"}
            self.send(cid, "Выберите сервис:", 
                     [[{"text": "📲 WhatsApp", "callback_data": "seller_wa"}],
                      [{"text": "👑 MAX", "callback_data": "seller_max"}]])
        
        elif d == "buyer":
            self.users[cid]["state"] = "wait_code"
            self.send(cid, "Введите код :")
        
        elif d == "seller_wa":
            self.users[cid] = {"role": "seller", "state": "menu", "service": "WA"}
            self.send(cid, "WhatsApp", 
                     [[{"text": "➕ Добавить", "callback_data": "add_wa"}],
                      [{"text": "📊 Мои", "callback_data": "my_wa"}]])
        
        elif d == "seller_max":
            self.users[cid] = {"role": "seller", "state": "menu", "service": "MAX"}
            self.send(cid, "MAX", 
                     [[{"text": "➕ Добавить", "callback_data": "add_max"}],
                      [{"text": "📊 Мои", "callback_data": "my_max"}]])
        
        elif d == "buyer_wa":
            self.users[cid] = {"role": "buyer", "state": "menu", "service": "WA"}
            self.send(cid, "WhatsApp", 
                     [[{"text": "📋 Свободные", "callback_data": "free_wa"}],
                      [{"text": "📦 Заказы", "callback_data": "orders_wa"}],
                      [{"text": "✅ Успешные", "callback_data": "success_wa"}]])
        
        elif d == "buyer_max":
            self.users[cid] = {"role": "buyer", "state": "menu", "service": "MAX"}
            self.send(cid, "MAX", 
                     [[{"text": "📋 Свободные", "callback_data": "free_max"}],
                      [{"text": "🔍 Найти", "callback_data": "find_max"}],
                      [{"text": "📦 Заказы", "callback_data": "orders_max"}],
                      [{"text": "✅ Успешные", "callback_data": "success_max"}]])
        
        elif d == "free_wa":
            free = [p for p, i in self.nums_wa.items() if i.get("st") == "free"]
            if free:
                self.send(cid, "Свободные WhatsApp:\n" + "\n".join([f"📱 {p}" for p in free[:5]]))
                btns = [[{"text": f"Выбрать {p}", "callback_data": f"pick_wa_{p}"}] for p in free[:5]]
                if btns: self.send(cid, "Выберите:", btns)
            else:
                self.send(cid, "Нет номеров")
        
        elif d == "free_max":
            free = [p for p, i in self.nums_max.items() if i.get("st") == "free"]
            if free:
                self.send(cid, "Свободные MAX:\n" + "\n".join([f"📱 {p}" for p in free[:5]]))
                btns = [[{"text": f"Выбрать {p}", "callback_data": f"pick_max_{p}"}] for p in free[:5]]
                if btns: self.send(cid, "Выберите:", btns)
            else:
                self.send(cid, "Нет номеров")
        
        elif d.startswith("pick_wa_"):
            ph = d.replace("pick_wa_", "")
            if ph in self.nums_wa and self.nums_wa[ph]["st"] == "free":
                self.order_wa(cid, ph)
            else:
                self.send(cid, "❌ Занят")
        
        elif d.startswith("pick_max_"):
            ph = d.replace("pick_max_", "")
            if ph in self.nums_max and self.nums_max[ph]["st"] == "free":
                self.order_max(cid, ph)
            else:
                self.send(cid, "❌ Занят")
        
        elif d == "wa_ok":
            self.update_wa_status(cid, "ok", "✅ Встал")
        
        elif d == "wa_fail":
            self.update_wa_status(cid, "fail", "❌ Не встал")
        
        elif d == "max_ok":
            self.update_max_status(cid, "ok", "✅ Встал")
        
        elif d == "max_fail":
            self.update_max_status(cid, "fail", "❌ Не встал")
        
        elif d.startswith("seller_wa_ok_"):
            ph = d.replace("seller_wa_ok_", "")
            self.handle_seller_wa_ok(cid, ph)
        
        elif d.startswith("seller_wa_resend_"):
            ph = d.replace("seller_wa_resend_", "")
            self.handle_seller_wa_resend(cid, ph)
        
        elif d.startswith("seller_wa_skip_"):
            ph = d.replace("seller_wa_skip_", "")
            self.handle_seller_wa_skip(cid, ph)
        
        elif d == "success_wa":
            success = []
            for p, i in self.nums_wa.items():
                if i.get("buyer") == cid and i.get("st") == "ok":
                    ok_t = i.get("ok_t", "?")
                    success.append(f"✅ {p} (встал: {ok_t})")
            
            if success:
                self.send(cid, "✅ Успешные WhatsApp:\n" + "\n".join(success[:5]))
                btns = []
                for p in success[:5]:
                    ph = p.split(" ")[1]
                    btns.append([{"text": f"💥 {ph} слетел", "callback_data": f"crash_wa_{ph}"}])
                if btns:
                    self.send(cid, "Отметить слетевший номер:", btns)
            else:
                self.send(cid, "Нет успешных номеров")
        
        elif d == "success_max":
            success = []
            for p, i in self.nums_max.items():
                if i.get("buyer") == cid and i.get("st") == "ok":
                    ok_t = i.get("ok_t", "?")
                    success.append(f"✅ {p} (встал: {ok_t})")
            
            if success:
                self.send(cid, "✅ Успешные MAX:\n" + "\n".join(success[:5]))
                btns = []
                for p in success[:5]:
                    ph = p.split(" ")[1]
                    btns.append([{"text": f"💥 {ph} слетел", "callback_data": f"crash_max_{ph}"}])
                if btns:
                    self.send(cid, "Отметить слетевший номер:", btns)
            else:
                self.send(cid, "Нет успешных номеров")
        
        elif d.startswith("crash_wa_"):
            ph = d.replace("crash_wa_", "")
            self.handle_crash(cid, ph, "WA")
        
        elif d.startswith("crash_max_"):
            ph = d.replace("crash_max_", "")
            self.handle_crash(cid, ph, "MAX")
        
        elif d == "orders_wa":
            orders = []
            for p, i in self.nums_wa.items():
                if i.get("buyer") == cid:
                    st = i.get("st", "")
                    if st == "ok": 
                        ok_t = i.get("ok_t", "?")
                        orders.append(f"✅ {p} (встал: {ok_t})")
                    elif st == "fail": 
                        fail_t = i.get("fail_t", "?")
                        orders.append(f"❌ {p} (не встал: {fail_t})")
                    elif st == "busy": orders.append(f"⏳ {p}")
                    elif st == "wait": orders.append(f"📨 {p}")
                    elif st == "crash": 
                        crash_t = i.get("crash_t", "?")
                        orders.append(f"💥 {p} (слетел: {crash_t})")
            if orders:
                self.send(cid, "Заказы WhatsApp:\n" + "\n".join(orders))
            else:
                self.send(cid, "Нет заказов")
        
        elif d == "orders_max":
            orders = []
            for p, i in self.nums_max.items():
                if i.get("buyer") == cid:
                    st = i.get("st", "")
                    if st == "ok": 
                        ok_t = i.get("ok_t", "?")
                        orders.append(f"✅ {p} (встал: {ok_t})")
                    elif st == "fail": 
                        fail_t = i.get("fail_t", "?")
                        orders.append(f"❌ {p} (не встал: {fail_t})")
                    elif st == "busy": orders.append(f"⏳ {p}")
                    elif st == "wait": orders.append(f"📨 {p}")
                    elif st == "crash": 
                        crash_t = i.get("crash_t", "?")
                        orders.append(f"💥 {p} (слетел: {crash_t})")
            if orders:
                self.send(cid, "Заказы MAX:\n" + "\n".join(orders))
            else:
                self.send(cid, "Нет заказов")
        
        elif d == "add_wa":
            self.users[cid]["state"] = "add_wa"
            self.send(cid, "Номер WhatsApp:")
        
        elif d == "add_max":
            self.users[cid]["state"] = "add_max"
            self.send(cid, "Номер MAX:")
        
        elif d == "my_wa":
            nums = []
            for p, i in self.nums_wa.items():
                if i.get("seller") == cid:
                    st = i.get("st", "")
                    if st == "free": nums.append(f"🟢 {p}")
                    elif st == "busy": nums.append(f"🟡 {p}")
                    elif st == "wait": nums.append(f"📨 {p}")
                    elif st == "ok": 
                        ok_t = i.get("ok_t", "?")
                        nums.append(f"✅ {p} (встал: {ok_t})")
                    elif st == "fail": 
                        fail_t = i.get("fail_t", "?")
                        nums.append(f"❌ {p} (не встал: {fail_t})")
                    elif st == "crash": 
                        crash_t = i.get("crash_t", "?")
                        nums.append(f"💥 {p} (слетел: {crash_t})")
            if nums:
                self.send(cid, "Мои WhatsApp:\n" + "\n".join(nums))
            else:
                self.send(cid, "Нет номеров")
        
        elif d == "my_max":
            nums = []
            for p, i in self.nums_max.items():
                if i.get("seller") == cid:
                    st = i.get("st", "")
                    if st == "free": nums.append(f"🟢 {p}")
                    elif st == "busy": nums.append(f"🟡 {p}")
                    elif st == "wait": nums.append(f"📨 {p}")
                    elif st == "ok": 
                        ok_t = i.get("ok_t", "?")
                        nums.append(f"✅ {p} (встал: {ok_t})")
                    elif st == "fail": 
                        fail_t = i.get("fail_t", "?")
                        nums.append(f"❌ {p} (не встал: {fail_t})")
                    elif st == "crash": 
                        crash_t = i.get("crash_t", "?")
                        nums.append(f"💥 {p} (слетел: {crash_t})")
            if nums:
                self.send(cid, "Мои MAX:\n" + "\n".join(nums))
            else:
                self.send(cid, "Нет номеров")
        
        elif d == "find_max":
            self.users[cid]["state"] = "find_max"
            self.send(cid, "Введите номер:")
    
    def update_wa_status(self, cid, status, text):
        for p, i in self.nums_wa.items():
            if i.get("buyer") == cid and i.get("st") == "wait":
                now = self.get_time()
                i["st"] = status
                i[f"{status}_t"] = now
                seller = i.get("seller")
                if seller: self.send(seller, f"{text} {p} {now}")
                self.send(cid, f"{text} {p}", 
                         [[{"text": "📋 Свободные", "callback_data": "free_wa"}],
                          [{"text": "📦 Заказы", "callback_data": "orders_wa"}],
                          [{"text": "✅ Успешные", "callback_data": "success_wa"}]])
                return
    
    def update_max_status(self, cid, status, text):
        for p, i in self.nums_max.items():
            if i.get("buyer") == cid and i.get("st") == "wait":
                now = self.get_time()
                i["st"] = status
                i[f"{status}_t"] = now
                seller = i.get("seller")
                if seller: self.send(seller, f"{text} {p} {now}")
                self.send(cid, f"{text} {p}", 
                         [[{"text": "📋 Свободные", "callback_data": "free_max"}],
                          [{"text": "🔍 Найти", "callback_data": "find_max"}],
                          [{"text": "📦 Заказы", "callback_data": "orders_max"}],
                          [{"text": "✅ Успешные", "callback_data": "success_max"}]])
                return
    
    def handle_crash(self, buyer, phone, service):
        now = self.get_time()
        if service == "WA" and phone in self.nums_wa:
            if self.nums_wa[phone].get("buyer") == buyer and self.nums_wa[phone]["st"] == "ok":
                self.nums_wa[phone]["st"] = "crash"
                self.nums_wa[phone]["crash_t"] = now
                seller = self.nums_wa[phone].get("seller")
                if seller: self.send(seller, f"💥 {phone} слетел {now}")
                self.send(buyer, f"💥 {phone} отмечен как слетевший", 
                         [[{"text": "📋 Свободные", "callback_data": "free_wa"}],
                          [{"text": "📦 Заказы", "callback_data": "orders_wa"}],
                          [{"text": "✅ Успешные", "callback_data": "success_wa"}]])
        
        elif service == "MAX" and phone in self.nums_max:
            if self.nums_max[phone].get("buyer") == buyer and self.nums_max[phone]["st"] == "ok":
                self.nums_max[phone]["st"] = "crash"
                self.nums_max[phone]["crash_t"] = now
                seller = self.nums_max[phone].get("seller")
                if seller: self.send(seller, f"💥 {phone} слетел {now}")
                self.send(buyer, f"💥 {phone} отмечен как слетевший", 
                         [[{"text": "📋 Свободные", "callback_data": "free_max"}],
                          [{"text": "🔍 Найти", "callback_data": "find_max"}],
                          [{"text": "📦 Заказы", "callback_data": "orders_max"}],
                          [{"text": "✅ Успешные", "callback_data": "success_max"}]])
    
    def fix_phone(self, p):
        p = p.strip()
        if p.startswith('+7') and len(p)==12 and p[1:].isdigit():
            return p
        elif p.startswith('8') and len(p)==11 and p.isdigit():
            return '+7' + p[1:]
        elif p.startswith('7') and len(p)==11 and p.isdigit():
            return '+' + p
        return None
    
    def add_num(self, cid, txt, service):
        p = self.fix_phone(txt)
        if not p:
            self.send(cid, "❌ Неверно")
            return
        
        now = self.get_time()
        if service == "WA":
            self.nums_wa[p] = {"seller": cid, "st": "free", "t": now}
            self.send(cid, f"✅ {p} WhatsApp", 
                     [[{"text": "➕ Добавить", "callback_data": "add_wa"}],
                      [{"text": "📊 Мои", "callback_data": "my_wa"}]])
        else:
            self.nums_max[p] = {"seller": cid, "st": "free", "t": now}
            self.send(cid, f"✅ {p} MAX", 
                     [[{"text": "➕ Добавить", "callback_data": "add_max"}],
                      [{"text": "📊 Мои", "callback_data": "my_max"}]])
        self.users[cid]["state"] = "menu"
    
    def order_wa(self, buyer, phone):
        now = self.get_time()
        self.nums_wa[phone]["st"] = "busy"
        self.nums_wa[phone]["t"] = now
        self.nums_wa[phone]["buyer"] = buyer
        seller = self.nums_wa[phone]["seller"]
        
        self.send(buyer, f"✅ {phone} WhatsApp\n📸 Отправьте скриншот с кодом!")
        self.users[buyer]["waiting_screenshot"] = phone
        
        self.send(seller, f"🎉 ЗАКАЗ WhatsApp!\n📱 {phone}\n⏳ Ожидайте скриншот", 
                 [[{"text": "➕ Добавить", "callback_data": "add_wa"}],
                  [{"text": "📊 Мои", "callback_data": "my_wa"}]])
        self.users[seller]["state"] = "wait_wa"
        self.users[seller]["phone"] = phone
    
    def order_max(self, buyer, phone):
        now = self.get_time()
        self.nums_max[phone]["st"] = "busy"
        self.nums_max[phone]["t"] = now
        self.nums_max[phone]["buyer"] = buyer
        seller = self.nums_max[phone]["seller"]
        
        self.send(buyer, f"✅ {phone} MAX\n⏳ Ожидайте SMS код", 
                 [[{"text": "📋 Свободные", "callback_data": "free_max"}],
                  [{"text": "🔍 Найти", "callback_data": "find_max"}],
                  [{"text": "📦 Заказы", "callback_data": "orders_max"}],
                  [{"text": "✅ Успешные", "callback_data": "success_max"}]])
        self.send(seller, f"🎉 ЗАКАЗ MAX!\n📱 {phone}\n📲 Отправьте SMS код", 
                 [[{"text": "➕ Добавить", "callback_data": "add_max"}],
                  [{"text": "📊 Мои", "callback_data": "my_max"}]])
        self.users[seller]["state"] = "wait_max"
        self.users[seller]["phone"] = phone
    
    def handle_wa_screenshot(self, buyer, m):
        phone = self.users[buyer].get("waiting_screenshot")
        if not phone or phone not in self.nums_wa:
            self.send(buyer, "❌ Ошибка")
            return
        
        file_id = m["photo"][-1]["file_id"]
        seller = self.nums_wa[phone]["seller"]
        now = self.get_time()
        
        self.req("sendPhoto", {
            "chat_id": seller,
            "photo": file_id,
            "caption": f"🗝️ Запрошен вход в [WhatsApp Россия] ({phone}).\n\nНа картинке — код, который прислал покупатель.\nИспользуй его чтобы впустить покупателя в ВЦ, затем нажми кнопку \"✅ Вошел\". Не медли, у тебя всего 3-4 минуты!\nЕсли не получается, нажми кнопку с ❌.",
            "reply_markup": {"inline_keyboard": 
                [[{"text": "✅ Вошел", "callback_data": f"seller_wa_ok_{phone}"}],
                 [{"text": "🔄 Перешли скрин", "callback_data": f"seller_wa_resend_{phone}"}],
                 [{"text": "❌ Скип", "callback_data": f"seller_wa_skip_{phone}"}]]}
        })
        
        self.nums_wa[phone]["st"] = "wait"
        self.nums_wa[phone]["t"] = now
        
        self.send(buyer, f"📸 Скриншот отправлен!\n📱 {phone}\nВы вошли?", 
                 [[{"text": f"✅ Встал ({now})", "callback_data": "wa_ok"}],
                  [{"text": f"❌ Не встал ({now})", "callback_data": "wa_fail"}]])
        self.users[buyer].pop("waiting_screenshot", None)
    
    def handle_seller_wa_ok(self, seller, phone):
        if phone in self.nums_wa:
            now = self.get_time()
            buyer = self.nums_wa[phone].get("buyer")
            if buyer:
                self.nums_wa[phone]["st"] = "ok"
                self.nums_wa[phone]["ok_t"] = now
                self.send(seller, f"✅ Вы вошли в WhatsApp\n📱 {phone}\n🕒 {now}", 
                         [[{"text": "➕ Добавить", "callback_data": "add_wa"}],
                          [{"text": "📊 Мои", "callback_data": "my_wa"}]])
                self.send(buyer, f"🎉 покупатель вошел в WhatsApp!\n📱 {phone}\n✅ Вход выполнен\n🕒 {now}", 
                         [[{"text": "📋 Свободные", "callback_data": "free_wa"}],
                          [{"text": "📦 Заказы", "callback_data": "orders_wa"}],
                          [{"text": "✅ Успешные", "callback_data": "success_wa"}]])
    
    def handle_seller_wa_resend(self, seller, phone):
        if phone in self.nums_wa:
            buyer = self.nums_wa[phone].get("buyer")
            if buyer:
                self.send(buyer, f"🔄 Сдатчик просит новый скриншот!\n📱 {phone}\n📸 Отправьте новый скриншот")
                self.send(seller, f"🔄 Запрос отправлен\n📱 {phone}")
                self.users[buyer]["waiting_screenshot"] = phone
                self.nums_wa[phone]["st"] = "busy"
    
    def handle_seller_wa_skip(self, seller, phone):
        if phone in self.nums_wa:
            now = self.get_time()
            buyer = self.nums_wa[phone].get("buyer")
            if buyer:
                self.nums_wa[phone]["st"] = "fail"
                self.nums_wa[phone]["fail_t"] = now
                self.send(seller, f"❌ Вы не смогли войти\n📱 {phone}\n🕒 {now}", 
                         [[{"text": "➕ Добавить", "callback_data": "add_wa"}],
                          [{"text": "📊 Мои", "callback_data": "my_wa"}]])
                self.send(buyer, f"❌ покупатель не смог войти\n📱 {phone}\n❌ Вход не выполнен\n🕒 {now}", 
                         [[{"text": "📋 Свободные", "callback_data": "free_wa"}],
                          [{"text": "📦 Заказы", "callback_data": "orders_wa"}],
                          [{"text": "✅ Успешные", "callback_data": "success_wa"}]])
    
    def send_code(self, seller, txt, service):
        if service == "MAX":
            phone = self.users[seller].get("phone")
            if phone and phone in self.nums_max:
                buyer = self.nums_max[phone].get("buyer")
                if buyer:
                    now = self.get_time()
                    self.send(buyer, f"📨 SMS КОД!\n📱 {phone}\n🔢 {txt}", 
                             [[{"text": f"✅ Встал ({now})", "callback_data": "max_ok"}],
                              [{"text": f"❌ Не встал ({now})", "callback_data": "max_fail"}]])
                    self.nums_max[phone]["st"] = "wait"
                    self.nums_max[phone]["t"] = now
                    self.send(seller, f"✅ Код отправлен", 
                             [[{"text": "➕ Добавить", "callback_data": "add_max"}],
                              [{"text": "📊 Мои", "callback_data": "my_max"}]])
                    self.users[seller]["state"] = "menu"
    
    def find_num(self, buyer, txt, service):
        p = self.fix_phone(txt)
        if p and service == "MAX":
            if p in self.nums_max:
                if self.nums_max[p]["st"] == "free":
                    self.order_max(buyer, p)
                else:
                    self.send(buyer, f"❌ {p} занят")
            else:
                self.send(buyer, f"❌ {p} нет")
        self.users[buyer]["state"] = "menu"
    
    def run(self):
        print("🤖 Бот запущен")
        last = 0
        while True:
            try:
                up = self.req(f"getUpdates?offset={last}" if last else "getUpdates")
                if up and up.get("ok"):
                    for u in up["result"]:
                        last = u["update_id"] + 1
                        if "callback_query" in u:
                            self.cb(u["callback_query"])
                        elif "message" in u:
                            self.msg(u["message"])
                time.sleep(0.1)
            except KeyboardInterrupt:
                print("\n🛑 Стоп")
                break
            except:
                time.sleep(5)

if __name__ == "__main__":
    TOKEN = "8489865823:AAFv2yJWKtCiw4iK6F__-W9nS8_Ex0BfY1g"
    if TOKEN == "ВАШ_ТОКЕН":
        TOKEN = input("Токен: ").strip()
    Bot(TOKEN).run()