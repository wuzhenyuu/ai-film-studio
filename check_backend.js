/**
 * 后端状态检测脚本
 * 在页面加载时检测后端是否运行
 */

(function() {
    let backendOnline = false;
    let checkInterval = null;

    // 检测后端状态
    async function checkBackend() {
        try {
            const res = await fetch('/api/state', { 
                method: 'GET',
                signal: AbortSignal.timeout(3000)
            });
            if (res.ok) {
                if (!backendOnline) {
                    backendOnline = true;
                    hideOfflineOverlay();
                    console.log('[Backend] 服务已连接');
                }
                return true;
            }
        } catch (e) {
            if (backendOnline) {
                backendOnline = false;
                showOfflineOverlay();
                console.log('[Backend] 服务已断开');
            }
            return false;
        }
        return false;
    }

    // 显示离线提示
    function showOfflineOverlay() {
        let overlay = document.getElementById('offline-overlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.id = 'offline-overlay';
            overlay.innerHTML = `
                <div style="
                    position: fixed;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background: rgba(0,0,0,0.9);
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    justify-content: center;
                    z-index: 99999;
                    color: #fff;
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                ">
                    <div style="font-size: 64px; margin-bottom: 20px;">⚠️</div>
                    <div style="font-size: 24px; margin-bottom: 10px; color: #ff6b6b;">服务未启动</div>
                    <div style="font-size: 16px; color: #888; margin-bottom: 30px;">
                        AI Film Studio 后端服务未运行
                    </div>
                    <div style="font-size: 14px; color: #aaa; background: #1a1a2e; padding: 20px 30px; border-radius: 8px;">
                        <div style="margin-bottom: 10px; color: #4ecdc4;">请按以下步骤启动：</div>
                        <div style="color: #fff;">1. 打开项目文件夹</div>
                        <div style="color: #fff;">2. 双击运行 <b style="color: #4ecdc4;">start.bat</b></div>
                        <div style="color: #fff;">3. 等待服务启动后刷新页面</div>
                    </div>
                    <button onclick="location.reload()" style="
                        margin-top: 20px;
                        padding: 12px 30px;
                        font-size: 16px;
                        background: #4ecdc4;
                        color: #000;
                        border: none;
                        border-radius: 6px;
                        cursor: pointer;
                    ">刷新页面</button>
                    <div style="margin-top: 20px; font-size: 12px; color: #555;">
                        自动检测中... <span id="check-status">●</span>
                    </div>
                </div>
            `;
            document.body.appendChild(overlay);
        }
        overlay.style.display = 'flex';
        
        // 闪烁检测状态
        const status = document.getElementById('check-status');
        if (status) {
            status.style.color = status.style.color === 'rgb(255, 107, 107)' ? '#555' : 'rgb(255, 107, 107)';
        }
    }

    // 隐藏离线提示
    function hideOfflineOverlay() {
        const overlay = document.getElementById('offline-overlay');
        if (overlay) {
            overlay.style.display = 'none';
        }
    }

    // 初始化检测
    function init() {
        // 首次检测
        checkBackend();
        
        // 定期检测（每5秒）
        checkInterval = setInterval(checkBackend, 5000);
    }

    // 页面加载后启动检测
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();