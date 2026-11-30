<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AuthDialog from './components/AuthDialog.vue'
import WallCanvas from './components/WallCanvas.vue'
import Toolbar from './components/Toolbar.vue'
import MoodBar from './components/MoodBar.vue'
import Avatar from './components/Avatar.vue'
import ProfileDialog from './components/ProfileDialog.vue'
import { useAuthStore } from './stores/auth'
import { useWallStore } from './stores/wall'

const auth = useAuthStore()
const wall = useWallStore()
const profileOpen = ref(false)

const onlineCount = computed(() => wall.onlineUsers.length)
const updatedLabel = computed(() => {
  const d = new Date(wall.lastUpdatedAt || Date.now())
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
})

onMounted(() => {
  // 只恢复登录态；连接由下方 watch(auth.user) 统一驱动，
  // 这样登录/注册/刷新三条路径都会连上 socket，无需刷新即可加载贴纸。
  auth.check()
})

onBeforeUnmount(() => wall.disconnect())

// 登录态从无到有：建立 socket 连接并拉取全量快照（修复登录后需刷新才显示贴纸）
watch(() => auth.user, (user, prev) => {
  if (user && !prev) wall.connect()
})

// 本人资料在其他设备被修改时，通过广播同步到本地 auth store（SC-20-3）
watch(() => wall.userProfiles[wall.viewerId], (profile) => {
  if (profile && auth.user && profile.id === auth.user.id) {
    auth.user.nickname = profile.nickname
    auth.user.avatarUrl = profile.avatarUrl
    auth.user.bio = profile.bio
    auth.user.color = profile.color
  }
})

// 运行期 token 失效：服务端推送 auth:expired 后跳回登录页（SC-03-3）
watch(() => wall.authExpired, (expired) => {
  if (!expired) return
  ElMessage.warning('登录状态已失效，请重新登录')
  wall.disconnect()
  auth.logout()
})

async function handleLogout() {
  profileOpen.value = false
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
    <span class="dock-logo">
      <svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#fff" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">
        <path d="M3.5 10.8 12 3.5l8.5 7.3" />
        <path d="M5.6 9.7V20h12.8V9.7" />
        <path d="M9.8 20v-5.6h4.4V20" />
      </svg>
    </span>
    <p>正在检查登录状态…</p>
  </div>

  <AuthDialog v-else-if="!auth.user" />

  <div v-else class="workspace">
    <!-- 左侧 dock：顶部 logo + 所有评论者/在线成员头像（在线绿点）+ 底部登录用户 -->
    <aside class="dock" aria-label="成员与在线状态">
      <button type="button" class="dock-logo home-btn" title="返回登录页" @click="handleLogout">
        <svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#fff" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">
          <path d="M3.5 10.8 12 3.5l8.5 7.3" />
          <path d="M5.6 9.7V20h12.8V9.7" />
          <path d="M9.8 20v-5.6h4.4V20" />
          <path d="M16.2 5.3V3.1h2.2v3.6" />
        </svg>
      </button>
      <div class="dock-members">
        <button
          v-for="user in wall.allMembers"
          :key="user.id"
          type="button"
          class="dock-member"
          :class="{ self: user.id === auth.user?.id }"
          :title="`${user.nickname || user.username || '成员'}${wall.onlineIdSet.has(user.id) ? '（在线）' : ''}`"
          @click="user.id === auth.user?.id && (profileOpen = true)"
        >
          <Avatar :user="user" :size="32" :online="wall.onlineIdSet.has(user.id)" />
        </button>
        <span v-if="wall.allMembers.length === 0" class="dock-empty">·</span>
      </div>
      <div class="dock-self">
        <button type="button" class="dock-member self" title="我的资料" @click="profileOpen = true">
          <Avatar :user="auth.user" :size="34" online />
        </button>
      </div>
    </aside>

    <section class="canvas-area">
      <!-- 悬浮统计头（参考图：居中标题 + 右上更新时间） -->
      <div class="board-head">
        <div class="board-title">共反馈 {{ wall.totalCount }} 条建议</div>
        <!-- 智能整理临时视图：点击整理后才显示参考图的情绪占比进度条 -->
        <MoodBar v-if="wall.organized" :comments="wall.comments" class="board-mood" />
      </div>
      <div class="board-updated">
        <i
          class="dot"
          :class="wall.connectionStatus === 'online' ? 'dot-green' : (wall.connectionStatus === 'reconnecting' ? 'dot-amber' : 'dot-gray')"
        />
        ☁ {{ wall.connectionStatus === 'online' ? '已同步' : (wall.connectionStatus === 'reconnecting' ? '重连中' : '已断开') }} · {{ updatedLabel }}
      </div>

      <WallCanvas />

      <div class="toolbar-dock">
        <Toolbar
          :mode="wall.mode"
          :organizing="wall.organizing"
          :organized="wall.organized"
          @change="wall.setMode"
          @organize="handleOrganize"
          @restore="wall.restoreLayout"
        />
      </div>
    </section>
  </div>

  <ProfileDialog v-if="auth.user" v-model="profileOpen" @logout="handleLogout" />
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
  background: var(--wall-surface);
  overflow: hidden;
}

/* 左侧窄 dock */
.dock {
  width: 56px;
  flex-shrink: 0;
  padding: 12px 0 14px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
  background: var(--wall-surface);
  border-right: 1px solid var(--wall-line);
  z-index: 20;
}
.dock-logo {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: #1d2129;
  color: #fff;
  font-size: 15px;
  flex-shrink: 0;
}
.home-btn { border: none; padding: 0; cursor: pointer; transition: background 0.15s ease, transform 0.15s ease; }
.home-btn:hover { background: #333a45; transform: translateY(-1px); }
.dock-member {
  display: inline-flex;
  padding: 0;
  border: none;
  background: transparent;
  cursor: default;
  border-radius: 50%;
  line-height: 0;
}
.dock-member.self { cursor: pointer; }
.dock-members {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  overflow-y: auto;
  width: 100%;
  padding: 4px 0;
}
.dock-members::-webkit-scrollbar { width: 0; }
.dock-empty { color: var(--wall-ink-soft); font-size: 18px; }
.dock-self {
  width: 100%;
  padding-top: 12px;
  border-top: 1px solid var(--wall-line);
  display: flex;
  justify-content: center;
  flex-shrink: 0;
}

.canvas-area {
  position: relative;
  flex: 1;
  min-width: 0;
  display: flex;
}
.board-head {
  position: absolute;
  top: 18px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 30;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  pointer-events: none;
}
.board-title {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.02em;
  color: #4b5563;
  white-space: nowrap;
}
.board-mood { margin-top: 4px; }
.board-updated {
  position: absolute;
  top: 22px;
  right: 26px;
  z-index: 30;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 10px;
  color: #b0b6c0;
  pointer-events: none;
}
.toolbar-dock {
  position: absolute;
  bottom: 26px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 60;
}
.dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.dot-green { background: #35c46a; }
.dot-amber { background: #e0a020; }
.dot-gray { background: var(--wall-neutral); }
@media (max-width: 720px) {
  .dock { width: 46px; }
  .board-updated { display: none; }
}
</style>
