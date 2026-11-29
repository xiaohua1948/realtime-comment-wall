<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'

const props = defineProps<{
  x: number
  y: number
  initialContent?: string
}>()

const emit = defineEmits<{
  (e: 'submit', content: string): void
  (e: 'cancel'): void
}>()

const content = ref(props.initialContent ?? '')
const textarea = ref<HTMLTextAreaElement | null>(null)
const MAX = 200

const trimmed = computed(() => content.value.trim())
const invalid = computed(() => trimmed.value.length === 0 || trimmed.value.length > MAX)
const counter = computed(() => `${trimmed.value.length}/${MAX}`)

watch(() => props.initialContent, (v) => { content.value = v ?? '' })
nextTick(() => textarea.value?.focus())

function submit() {
  if (invalid.value) return
  emit('submit', trimmed.value)
}
</script>

<template>
  <div class="editor-bubble" :style="{ left: `${x}px`, top: `${y}px` }" @pointerdown.stop>
    <textarea
      ref="textarea"
      v-model="content"
      rows="3"
      :placeholder="'写下你的建议…'"
      maxlength="220"
    />
    <div class="editor-foot">
      <span class="counter" :class="{ over: trimmed.length > MAX }">{{ counter }}</span>
      <div class="actions">
        <button type="button" class="btn ghost" @click="emit('cancel')">取消</button>
        <button type="button" class="btn primary" :disabled="invalid" @click="submit">
          {{ initialContent ? '保存' : '发布' }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.editor-bubble {
  position: absolute;
  z-index: 100;
  width: 240px;
  padding: 12px;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 16px 40px rgba(31, 45, 61, 0.24);
  border: 1px solid var(--wall-line);
}
textarea {
  width: 100%;
  border: none;
  outline: none;
  resize: none;
  font: inherit;
  font-size: 13px;
  line-height: 1.5;
  color: var(--wall-ink);
}
.editor-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 8px;
}
.counter { font-size: 11px; color: var(--wall-ink-soft); }
.counter.over { color: var(--wall-negative); }
.actions { display: flex; gap: 6px; }
.btn {
  border: none;
  border-radius: 8px;
  padding: 6px 12px;
  font-size: 12px;
  cursor: pointer;
}
.btn.ghost { background: var(--wall-bg-soft); color: var(--wall-ink-soft); }
.btn.primary { background: var(--wall-brand); color: #fff; }
.btn.primary:disabled { opacity: 0.45; cursor: not-allowed; }
</style>
