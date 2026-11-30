<script setup lang="ts">
import { computed } from 'vue'
import type { Comment, Mode, User } from '../api/types'
import Avatar from './Avatar.vue'
import { stickyColorFor } from '../utils/stickyColor'

const props = defineProps<{
  comment: Comment
  mode: Mode
  isAuthor: boolean
  dragging: boolean
  author?: User
}>()

const emit = defineEmits<{
  (e: 'pointerdown', event: PointerEvent, comment: Comment): void
  (e: 'click-like', comment: Comment): void
  (e: 'click-edit', comment: Comment): void
}>()

// 贴纸主色按 id 确定性分配（对齐原型的多彩便签），mood 仅作语义标记
const palette = computed(() => stickyColorFor(props.comment.id))
const cardStyle = computed(() => ({
  left: `${props.comment.x}px`,
  top: `${props.comment.y}px`,
  background: palette.value.bg,
  '--tape-color': palette.value.tape,
}))
const dateLabel = computed(() => {
  const d = new Date(props.comment.createdAt)
  if (Number.isNaN(d.getTime())) return ''
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
})
const displayName = computed(() => props.author?.nickname || props.comment.authorId.slice(0, 10))

function onPointerDown(event: PointerEvent) {
  emit('pointerdown', event, props.comment)
}
function onLike() {
  emit('click-like', props.comment)
}
</script>

<template>
  <article
    class="sticky-card"
    :class="[`mood-${comment.mood}`, `mode-${mode}`, { dragging, 'is-author': isAuthor }]"
    :style="cardStyle"
    @pointerdown="onPointerDown"
  >
    <span class="tape" aria-hidden="true" />
    <p class="content" @dblclick="emit('click-edit', comment)">{{ comment.content }}</p>
    <footer class="meta">
      <Avatar :user="author" :size="28" />
      <div class="author-info">
        <span class="author-name">{{ displayName }}</span>
        <time>{{ dateLabel }}</time>
      </div>
      <button
        class="like-btn"
        :class="{ liked: comment.likedByMe }"
        type="button"
        :title="isAuthor ? '不能给自己的卡片点赞' : (comment.likedByMe ? '取消点赞' : '点赞')"
        @pointerdown.stop
        @click.stop="onLike"
      >
        <span class="heart">{{ comment.likedByMe ? '♥' : '♡' }}</span>
        <span class="count">{{ comment.likeCount }}</span>
      </button>
    </footer>
  </article>
</template>

<style scoped>
.sticky-card {
  position: absolute;
  width: 232px;
  min-height: 136px;
  padding: 28px 18px 14px;
  border-radius: 3px;
  box-shadow: 0 8px 20px rgba(31, 45, 61, 0.16);
  user-select: none;
  transition: box-shadow 0.15s ease;
  touch-action: none;
}
.sticky-card.mode-move { cursor: grab; }
.sticky-card.mode-create { cursor: pointer; }
.sticky-card.mode-like { cursor: default; }
.sticky-card.dragging { cursor: grabbing; box-shadow: 0 18px 36px rgba(31, 45, 61, 0.28); z-index: 50; }

/* 顶部斜贴胶带：颜色随配色变化 */
.tape {
  position: absolute;
  top: -11px;
  left: 50%;
  width: 76px;
  height: 22px;
  transform: translateX(-50%) rotate(-4deg);
  background: var(--tape-color, rgba(255, 255, 255, 0.6));
  opacity: 0.72;
  border-left: 1px dashed rgba(0, 0, 0, 0.05);
  border-right: 1px dashed rgba(0, 0, 0, 0.05);
}
.content {
  margin: 0 0 18px;
  font-size: 14px;
  line-height: 1.6;
  color: #2b3440;
  white-space: pre-wrap;
  word-break: break-word;
}
.meta {
  display: flex;
  align-items: center;
  gap: 8px;
}
.author-info { min-width: 0; flex: 1; }
.author-name {
  display: block;
  font-size: 11px;
  font-weight: 600;
  color: #4b5563;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
time { display: block; font-size: 9px; color: #9aa0aa; }
.like-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border: none;
  background: transparent;
  color: #a2a8b2;
  font-size: 12px;
  cursor: pointer;
  padding: 4px;
}
.like-btn.liked { color: #e0425e; }
.heart { font-size: 16px; }
.count { font-variant-numeric: tabular-nums; }
</style>
