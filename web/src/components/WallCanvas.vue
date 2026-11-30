<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { Comment } from '../api/types'
import { computeLayout, toVirtual } from '../utils/coordinate'
import { useWallStore } from '../stores/wall'
import StickyCard from './StickyCard.vue'
import CommentEditor from './CommentEditor.vue'

const wall = useWallStore()

const viewport = ref<HTMLDivElement | null>(null)
const vw = ref(1920)
const vh = ref(1080)
const layout = computed(() => computeLayout(vw.value, vh.value))
const canvasStyle = computed(() => ({
  transform: `scale(${layout.value.scale})`,
  left: `${layout.value.offsetX}px`,
  top: `${layout.value.offsetY}px`,
}))

// 编辑气泡：mode=create 为新建，mode=edit 为编辑已有贴纸
const editor = ref<{ x: number; y: number; id?: string; content?: string } | null>(null)

// 拖动状态
const draggingId = ref<string | null>(null)
const dragOffset = ref({ x: 0, y: 0 })
let lastBroadcast = 0
let resizeObserver: ResizeObserver | null = null

function measure() {
  if (!viewport.value) return
  vw.value = viewport.value.clientWidth
  vh.value = viewport.value.clientHeight
}

onMounted(() => {
  measure()
  resizeObserver = new ResizeObserver(measure)
  if (viewport.value) resizeObserver.observe(viewport.value)
})
onBeforeUnmount(() => resizeObserver?.disconnect())

function authorOf(comment: Comment) {
  // 从快照资料表取，作者离线后仍能正确渲染昵称/头像（SC-20-4）
  return wall.userProfiles[comment.authorId]
}

function onCanvasClick(event: PointerEvent) {
  if (!viewport.value) return
  if (wall.mode !== 'create') return
  const rect = viewport.value.getBoundingClientRect()
  const point = toVirtual(event.clientX, event.clientY, rect)
  editor.value = { x: point.x, y: point.y }
}

function onCardPointerDown(event: PointerEvent, comment: Comment) {
  if (wall.mode === 'like') return  // 点赞模式交给按钮处理
  if (wall.mode === 'create') {
    // 作者双击编辑由 StickyCard 的 dblclick 触发，这里点击不拦截
    return
  }
  if (wall.mode === 'move') {
    if (comment.authorId !== wall.viewerId) {
      ElMessage.warning('只能拖动自己的贴纸')
      return
    }
    if (!viewport.value) return
    const rect = viewport.value.getBoundingClientRect()
    const point = toVirtual(event.clientX, event.clientY, rect)
    draggingId.value = comment.id
    dragOffset.value = { x: point.x - comment.x, y: point.y - comment.y }
    ;(event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId)
  }
}

function onPointerMove(event: PointerEvent) {
  if (!draggingId.value || !viewport.value) return
  const rect = viewport.value.getBoundingClientRect()
  const point = toVirtual(event.clientX, event.clientY, rect)
  const nx = point.x - dragOffset.value.x
  const ny = point.y - dragOffset.value.y

  // 拖动过程约 30fps 节流广播（本地更新与 emit 同步节流）
  const now = Date.now()
  if (now - lastBroadcast >= 33) {
    lastBroadcast = now
    wall.movingComment(draggingId.value, nx, ny)
  }
}

function onPointerUp() {
  if (!draggingId.value) return
  const id = draggingId.value
  const target = wall.comments.find((c) => c.id === id)
  draggingId.value = null
  if (target) {
    wall.moveComment(id, target.x, target.y).then((error) => {
      if (error) ElMessage.error(error)
    })
  }
}

function onLike(comment: Comment) {
  if (comment.authorId === wall.viewerId) {
    ElMessage.warning('不能给自己的卡片点赞')
    return
  }
  wall.toggleLike(comment.id).then((error) => {
    if (error) ElMessage.error(error)
  })
}

function onEdit(comment: Comment) {
  if (comment.authorId !== wall.viewerId) {
    ElMessage.warning('只能编辑自己的卡片')
    return
  }
  editor.value = { x: comment.x, y: comment.y, id: comment.id, content: comment.content }
}

async function onSubmitEditor(content: string) {
  if (!editor.value) return
  const current = editor.value
  editor.value = null
  const error = current.id
    ? await wall.editComment(current.id, content)
    : await wall.addComment(content, current.x, current.y)
  if (error) ElMessage.error(error)
  else ElMessage.success(current.id ? '已保存修改' : '贴纸已发布')
}
</script>

<template>
  <div
    ref="viewport"
    class="canvas-viewport"
    :class="`mode-${wall.mode}`"
    @pointerdown="onCanvasClick"
    @pointermove="onPointerMove"
    @pointerup="onPointerUp"
    @pointercancel="onPointerUp"
  >
    <div class="canvas-world" :style="canvasStyle">
      <StickyCard
        v-for="comment in wall.comments"
        :key="comment.id"
        :comment="comment"
        :mode="wall.mode"
        :is-author="comment.authorId === wall.viewerId"
        :dragging="draggingId === comment.id"
        :author="authorOf(comment)"
        @pointerdown="onCardPointerDown"
        @click-like="onLike"
        @click-edit="onEdit"
      />
      <CommentEditor
        v-if="editor"
        :x="editor.x"
        :y="editor.y"
        :initial-content="editor.content"
        @submit="onSubmitEditor"
        @cancel="editor = null"
      />
    </div>
  </div>
</template>

<style scoped>
.canvas-viewport {
  position: relative;
  flex: 1;
  width: 100%;
  height: 100%;
  overflow: hidden;
  /* 需求图背景：浅灰白底 + 均匀淡紫小叉点阵（内联 SVG，避免额外资源） */
  background-color: #fbfcfd;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='36' height='36' viewBox='0 0 36 36'%3E%3Cpath d='M16.5 16.5 L19.5 19.5 M19.5 16.5 L16.5 19.5' stroke='%23d8d8e8' stroke-width='0.9' stroke-linecap='round'/%3E%3C/svg%3E");
  background-repeat: repeat;
  background-size: 36px 36px;
}
.canvas-viewport.mode-create { cursor: crosshair; }
.canvas-world {
  position: absolute;
  width: 1920px;
  height: 1080px;
  transform-origin: top left;
}
</style>
