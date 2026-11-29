<script setup lang="ts">
import { computed } from 'vue'
import type { Comment, Mode, User } from '../api/types'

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

const moodClass = computed(() => `mood-${props.comment.mood}`)
const dateLabel = computed(() => {
  const d = new Date(props.comment.createdAt)
  if (Number.isNaN(d.getTime())) return ''
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
})
const displayName = computed(() => props.author?.nickname || props.comment.authorId.slice(0, 10))
const initial = computed(() => displayName.value.slice(0, 1).toUpperCase())
const avatarColor = computed(() => props.author?.color || '#6b7280')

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
    :class="[moodClass, `mode-${mode}`, { dragging, 'is-author': isAuthor }]"
    :style="{ left: `${comment.x}px`, top: `${comment.y}px` }"
    @pointerdown="onPointerDown"
  >
    <span class="tape" aria-hidden="true" />
    <p class="content" @dblclick="emit('click-edit', comment)">{{ comment.content }}</p>
    <footer class="meta">
      <span class="author-avatar" :style="{ background: avatarColor }">{{ initial }}</span>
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
        <span class="heart">♥</span>
        <span class="count">{{ comment.likeCount }}</span>
      </button>
    </footer>
  </article>
</template>

<style scoped>
.sticky-card {
  position: absolute;
  width: 220px;
  min-height: 132px;
  padding: 26px 18px 14px;
  border-radius: 4px;
  box-shadow: 0 10px 24px rgba(31, 45, 61, 0.16);
  user-select: none;
  transition: box-shadow 0.15s ease;
  touch-action: none;
}
.sticky-card.mode-move { cursor: grab; }
.sticky-card.mode-create { cursor: pointer; }
.sticky-card.mode-like { cursor: default; }
.sticky-card.dragging { cursor: grabbing; box-shadow: 0 18px 36px rgba(31, 45, 61, 0.28); z-index: 50; }
.mood-positive { background: #d9f2e2; }
.mood-neutral { background: #e9edf2; }
.mood-negative { background: #fbe0e1; }

.tape {
  position: absolute;
  top: -10px;
  left: 50%;
  width: 74px;
  height: 24px;
  transform: translateX(-50%) rotate(-3deg);
  background: rgba(255, 255, 255, 0.55);
  border-left: 1px dashed rgba(0, 0, 0, 0.06);
  border-right: 1px dashed rgba(0, 0, 0, 0.06);
}
.content {
  margin: 0 0 18px;
  font-size: 14px;
  line-height: 1.55;
  color: #1f2733;
  white-space: pre-wrap;
  word-break: break-word;
}
.meta {
  display: flex;
  align-items: center;
  gap: 8px;
}
.author-avatar {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 11px;
  flex-shrink: 0;
}
.author-info { min-width: 0; flex: 1; }
.author-name {
  display: block;
  font-size: 11px;
  font-weight: 600;
  color: #374151;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
time { display: block; font-size: 9px; color: #8b93a1; }
.like-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border: none;
  background: transparent;
  color: #9aa0aa;
  font-size: 12px;
  cursor: pointer;
  padding: 4px;
}
.like-btn.liked { color: #e0425e; }
.heart { font-size: 15px; }
.count { font-variant-numeric: tabular-nums; }
</style>
