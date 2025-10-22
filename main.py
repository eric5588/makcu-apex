import asyncio
import threading
import json
from makcu import create_async_controller, MouseButton

CONFIG_FILE = "recoil_settings.json"

class MakcuJitter:
    def __init__(self, makcu, loop):
        self.makcu = makcu
        self.loop = loop

        # 參數
        self.jitter_interval = 0.01
        self.hipfire_sens = 1.0
        self.ads_sens = 1.0
        self.fine_tune_offset = 0

        # 狀態
        self.left_pressed = False
        self.right_pressed = False
        self.is_running = False
        self._is_moving = False

        # 嘗試載入設定
        self.load_config()

    def calculate_base(self):
        try:
            return int((6 / (self.hipfire_sens * self.ads_sens)) + 3 + self.fine_tune_offset)
        except ZeroDivisionError:
            return 5

    def calculate_decline_threshold(self):
        return int(10 * self.hipfire_sens)

    async def _jitter_loop(self):
        base_range = self.calculate_base()
        decline = base_range * 12
        decline_threshold = self.calculate_decline_threshold()
        time_counter = 0
        total_duration = 0

        print("→ 壓槍開始")

        while self.is_running and self.left_pressed and self.right_pressed:
            await asyncio.sleep(self.jitter_interval)

            if self._is_moving:
                continue
            self._is_moving = True
            try:
                await self.makcu.move(base_range, -base_range)
                await asyncio.sleep(self.jitter_interval)
                await self.makcu.move(-base_range, base_range)

                total_duration += 2 * self.jitter_interval * 1000
                time_counter += 2 * self.jitter_interval * 1000

                if total_duration < 2000 and time_counter >= decline_threshold:
                    await self.makcu.move(0, max(1, int(decline / 18)))
                    time_counter = 0
                    decline = int(decline * 0.85) if decline > 0 else 0
            finally:
                self._is_moving = False

        print("← 壓槍停止")

    def on_button_event(self, button: MouseButton, pressed: bool):
        if button == MouseButton.LEFT:
            self.left_pressed = pressed
        elif button == MouseButton.RIGHT:
            self.right_pressed = pressed
        else:
            return

        if self.left_pressed and self.right_pressed:
            if not self.is_running:
                self.is_running = True
                asyncio.run_coroutine_threadsafe(self._jitter_loop(), self.loop)
        else:
            self.is_running = False

    def print_status(self):
        print(f"\n[當前設定] 抖動間隔: {self.jitter_interval:.3f}s, hipfire_sens: {self.hipfire_sens}, ads_sens: {self.ads_sens}, fine_tune_offset: {self.fine_tune_offset}")

    # JSON 設定操作
    def save_config(self):
        data = {
            "jitter_interval": self.jitter_interval,
            "hipfire_sens": self.hipfire_sens,
            "ads_sens": self.ads_sens,
            "fine_tune_offset": self.fine_tune_offset
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f, indent=4)
        print(f"✅ 設定已保存到 {CONFIG_FILE}")

    def load_config(self):
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
            self.jitter_interval = data.get("jitter_interval", 0.01)
            self.hipfire_sens = data.get("hipfire_sens", 1.0)
            self.ads_sens = data.get("ads_sens", 1.0)
            self.fine_tune_offset = data.get("fine_tune_offset", 0)
            print(f"✅ 設定已從 {CONFIG_FILE} 載入")
        except FileNotFoundError:
            print("⚠ 沒有找到設定檔，使用預設值")

    def delete_config(self):
        import os
        if os.path.exists(CONFIG_FILE):
            os.remove(CONFIG_FILE)
            print(f"🗑 已刪除 {CONFIG_FILE}")
        else:
            print("⚠ 沒有設定檔可刪除")

    def control_console(self):
        while True:
            print("\n控制台命令: 1.間隔 2.hipfire 3.ads 4.offset 5.顯示設定 6.保存 7.載入 8.刪除 9.離開")
            cmd = input(">> ").strip()
            if cmd == "1":
                val = input("新的抖動間隔(s): ")
                try:
                    self.jitter_interval = float(val)
                except:
                    print("輸入錯誤")
            elif cmd == "2":
                val = input("新的 hipfire_sens: ")
                try:
                    self.hipfire_sens = float(val)
                except:
                    print("輸入錯誤")
            elif cmd == "3":
                val = input("新的 ads_sens: ")
                try:
                    self.ads_sens = float(val)
                except:
                    print("輸入錯誤")
            elif cmd == "4":
                val = input("新的 fine_tune_offset: ")
                try:
                    self.fine_tune_offset = int(val)
                except:
                    print("輸入錯誤")
            elif cmd == "5":
                self.print_status()
            elif cmd == "6":
                self.save_config()
            elif cmd == "7":
                self.load_config()
            elif cmd == "8":
                self.delete_config()
            elif cmd == "9":
                print("退出控制台")
                break
            else:
                print("無效指令")

async def main():
    print("正在連線 Makcu 裝置...")
    loop = asyncio.get_running_loop()
    async with await create_async_controller(debug=True, auto_reconnect=True) as makcu:
        print("✅ 連線成功，開始監聽滑鼠按鍵事件...")

        jitter = MakcuJitter(makcu, loop)
        await makcu.set_button_callback(jitter.on_button_event)
        await makcu.enable_button_monitoring(True)

        # 啟動控制台在獨立線程，不阻塞事件迴圈
        threading.Thread(target=jitter.control_console, daemon=True).start()

        print("\n準備就緒。請同時按下滑鼠左右鍵觸發移動。")
        print("按 CTRL+C 結束程式。")

        while True:
            await asyncio.sleep(0.1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 已結束監聽。")
