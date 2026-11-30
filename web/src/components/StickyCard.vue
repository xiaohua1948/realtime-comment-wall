<script setup lang="ts">
import { computed } from 'vue'
import type { Comment, Mode, User } from '../api/types'
import Avatar from './Avatar.vue'
import { moodBgFor } from '../utils/moodColor'
import { stickyColorFor } from '../utils/stickyColor'
import { formatDateTime } from '../utils/time'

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

// 底色按情绪语义（正面绿/负面粉红/中性白，发布时按文字分类）；胶带为多彩装饰色按 id 分配
const bg = computed(() => moodBgFor(props.comment.mood))
const tapeColor = computed(() => stickyColorFor(props.comment.id).tape)
const cardStyle = computed(() => ({
  left: `${props.comment.x}px`,
  top: `${props.comment.y}px`,
  background: bg.value,
  '--tape-color': tapeColor.value,
}))
const dateLabel = computed(() => formatDateTime(props.comment.createdAt))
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
  display: flex;
  flex-direction: column;
  font-family: 'Microsoft YaHei', '微软雅黑', sans-serif; /* 评论贴纸字体：微软雅黑优先 */
  width: 195px;
  min-height: 132px;
  padding: 26px 16px 12px;
  border-radius: 8px;
  box-shadow: 0 6px 18px rgba(31, 45, 61, 0.14);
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
  top: -9px;
  left: 50%;
  width: 64px;
  height: 18px;
  transform: translateX(-50%) rotate(-4deg);
  background: var(--tape-color, rgba(255, 255, 255, 0.6));
  opacity: 0.78;
  border-left: 1px dashed rgba(0, 0, 0, 0.05);
  border-right: 1px dashed rgba(0, 0, 0, 0.05);
}
.content {
  margin: 0;
  font-size: 11px;
  line-height: 1.55;
  color: #3c3c3c;
  white-space: pre-wrap;
  word-break: break-word;
}
.meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: auto; /* 头像/时间/点赞始终贴在卡片最下面 */
  padding-top: 14px; /* 正文与底部信息的最小间距 */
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
.like-btn.liked { color: #ff236e; }
.heart { font-size: 16px; }
.count { font-variant-numeric: tabular-nums; }
</style>
