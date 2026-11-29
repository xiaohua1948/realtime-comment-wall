<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { computed, onBeforeUnmount, onMounted, watch } from 'vue'
import AuthDialog from './components/AuthDialog.vue'
import WallCanvas from './components/WallCanvas.vue'
import Toolbar from './components/Toolbar.vue'
import MoodBar from './components/MoodBar.vue'
import { useAuthStore } from './stores/auth'
import { useWallStore } from './stores/wall'

const auth = useAuthStore()
const wall = useWallStore()

const onlineCount = computed(() => wall.onlineUsers.length)
const updatedLabel = computed(() => {
  const d = new Date(wall.lastUpdatedAt || Date.now())
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
})

onMounted(() => {
  auth.check().then((ok) => {
    if (ok) wall.connect()
  })
})

onBeforeUnmount(() => wall.disconnect())

// 运行期 token 失效：服务端推送 auth:expired 后跳回登录页（SC-03-3）
watch(() => wall.authExpired, (expired) => {
  if (!expired) return
  ElMessage.warning('登录状态已失效，请重新登录')
  wall.disconnect()
  auth.logout()
})

async function handleLogout() {
  wall.disconnect()
  await auth.logout()
  ElMessage.success('已退出登录')
}

// 智能整理：请求服务端按情绪聚类，结果通过 wall:reorganized 广播统一更新
async function handleOrganize() {
  const err = await wall.organize()
  if (err) ElMessage.error(err)
  else ElMessage.success('已按情绪智能整理画布')
}
</script>

<template>
  <div v-if="!auth.ready" class="boot-screen">
    <span class="wall-brand-mark">E</span>
    <p>正在检查登录状态…</p>
  </div>

  <AuthDialog v-else-if="!auth.user" />

  <div v-else class="workspace">
    <header class="topbar">
      <div class="brand">
        <span class="wall-brand-mark">E</span>
        <div>
          <strong>实时评论墙</strong>
          <small>EagleEye feedback wall</small>
        </div>
      </div>
      <div class="board-summary">
        <span class="summary-title">共反馈 {{ wall.totalCount }} 条建议</span>
        <MoodBar :comments="wall.comments" />
        <span class="summary-time">
          <i
            class="dot"
            :class="wall.connectionStatus === 'online' ? 'dot-green' : (wall.connectionStatus === 'reconnecting' ? 'dot-amber' : 'dot-gray')"
          />
          {{ wall.connectionStatus === 'online' ? '实时同步中' : (wall.connectionStatus === 'reconnecting' ? '重连中…' : '连接已断开') }}
          · {{ updatedLabel }} 更新
        </span>
      </div>
      <div class="user-area">
        <span class="online-chip"><i class="dot dot-green" />{{ onlineCount }} 人在线</span>
        <span class="avatar" :style="{ background: auth.user.color }">
          {{ auth.user.nickname.slice(0, 1) }}
        </span>
        <div class="user-meta">
          <strong>{{ auth.user.nickname }}</strong>
          <small>@{{ auth.user.username }}</small>
        </div>
        <el-button size="small" plain @click="handleLogout">退出登录</el-button>
      </div>
    </header>

    <div class="workspace-body">
      <aside class="presence-rail" aria-label="在线成员">
        <div
          v-for="user in wall.onlineUsers"
          :key="user.id"
          class="presence-avatar"
          :style="{ background: user.color }"
          :title="user.nickname"
        >
          {{ user.nickname.slice(0, 1) }}
        </div>
        <span v-if="onlineCount === 0" class="presence-empty">—</span>
      </aside>

      <section class="canvas-area">
        <WallCanvas />
        <div class="toolbar-dock">
          <Toolbar :mode="wall.mode" :organizing="wall.organizing" @change="wall.setMode" @organize="handleOrganize" />
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.boot-screen {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: var(--wall-ink-soft);
  font-size: 13px;
}
.workspace {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--wall-bg);
  overflow: hidden;
}
.topbar {
  height: 72px;
  padding: 0 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;
  background: var(--wall-surface);
  border-bottom: 1px solid var(--wall-line);
  z-index: 10;
}
.brand,
.user-area {
  display: flex;
  align-items: center;
  gap: 12px;
}
.brand strong,
.user-meta strong {
  display: block;
  font-size: 14px;
  font-weight: 500;
}
.brand small,
.user-meta small {
  display: block;
  margin-top: 2px;
  font-size: 11px;
  color: var(--wall-ink-soft);
}
.board-summary { text-align: center; display: flex; flex-direction: column; align-items: center; gap: 3px; }
.summary-title { display: block; font-size: 15px; font-weight: 500; }
.summary-time { display: block; margin-top: 2px; font-size: 10px; color: var(--wall-ink-soft); }
.online-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border-radius: 999px;
  background: var(--wall-brand-soft);
  color: var(--wall-brand-deep);
  font-size: 11px;
}
.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 14px;
}
.workspace-body {
  flex: 1;
  display: flex;
  min-height: 0;
}
.presence-rail {
  width: 64px;
  flex-shrink: 0;
  padding: 16px 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  background: var(--wall-surface);
  border-right: 1px solid var(--wall-line);
  overflow-y: auto;
}
.presence-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 13px;
  flex-shrink: 0;
  box-shadow: 0 4px 10px rgba(31, 45, 61, 0.14);
}
.presence-empty { color: var(--wall-ink-soft); font-size: 12px; }
.canvas-area {
  position: relative;
  flex: 1;
  min-width: 0;
  display: flex;
}
.toolbar-dock {
  position: absolute;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 60;
}
.dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; margin-right: 4px; }
.dot-green { background: var(--wall-positive); }
.dot-amber { background: #e0a020; }
.dot-gray { background: var(--wall-neutral); }
@media (max-width: 720px) {
  .topbar { padding: 0 16px; }
  .user-meta, .online-chip { display: none; }
  .presence-rail { width: 48px; }
}
</style>
