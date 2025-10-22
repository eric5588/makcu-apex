import asyncio
from makcu import create_async_controller, MouseButton

class MouseTrigger:
    def __init__(self, makcu_controller, loop):
        self.makcu = makcu_controller
        self.loop = loop
        self.button_states = {MouseButton.LEFT: False, MouseButton.RIGHT: False}
        self._is_moving = False

    async def _trigger_move(self):
        """非同步移動函式"""
        if self._is_moving:
            return
        self._is_moving = True
        print("⚡ 左右鍵同時按下！移動滑鼠 (20, 0)...")
        try:
            await self.makcu.move(20, 0)
        except Exception as e:
            print(f"移動錯誤: {e}")
        finally:
            self._is_moving = False

    def on_button_event(self, button: MouseButton, pressed: bool):
        """回呼函式，同步線程呼叫"""
        if button not in self.button_states:
            return

        self.button_states[button] = pressed

        # 左右鍵都按下才觸發
        if self.button_states[MouseButton.LEFT] and self.button_states[MouseButton.RIGHT]:
            # 安全地提交非同步任務到事件迴圈
            asyncio.run_coroutine_threadsafe(self._trigger_move(), self.loop)

async def main():
    print("正在連線 Makcu 裝置...")
    loop = asyncio.get_running_loop()

    async with await create_async_controller(debug=True, auto_reconnect=True) as makcu:
        print("✅ 連線成功，開始監聽滑鼠按鍵事件...")

        # 建立觸發器
        trigger = MouseTrigger(makcu, loop)

        # 註冊回呼
        await makcu.set_button_callback(trigger.on_button_event)


        # 啟用按鍵監聽
        await makcu.enable_button_monitoring(True)

        print("準備就緒。請同時按下滑鼠左右鍵觸發移動。")
        print("按 CTRL+C 結束程式。")

        # 保持程式運行
        try:
            while True:
                await asyncio.sleep(0.1)
        except KeyboardInterrupt:
            print("\n🛑 已結束監聽。")

if __name__ == "__main__":
    asyncio.run(main())
