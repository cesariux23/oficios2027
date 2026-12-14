<script setup>
defineProps({
  variant: {
    type: String,
    default: 'primary' // 'primary' | 'secondary' | 'danger' | 'ghost'
  },
  type: {
    type: String,
    default: 'button'
  },
  loading: {
    type: Boolean,
    default: false
  },
  disabled: {
    type: Boolean,
    default: false
  }
})

const variants = {
  primary: 'bg-rose-900 hover:bg-rose-950 text-white shadow-xs',
  secondary: 'bg-white hover:bg-gray-50 text-gray-700 border border-gray-300 shadow-xs',
  danger: 'bg-red-700 hover:bg-red-800 text-white shadow-xs',
  ghost: 'text-gray-600 hover:text-rose-900 hover:bg-rose-50'
}
</script>

<template>
  <button
    :type="type"
    :disabled="disabled || loading"
    :class="[
      'inline-flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium rounded-lg transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed',
      variants[variant]
    ]"
  >
    <slot />
  </button>
</template>
