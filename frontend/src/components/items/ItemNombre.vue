<script setup lang="ts">
import getIconExtension from '@/utils/iconMap'
import { Folder } from 'lucide-vue-next'

defineProps<{ nombre: string; tipo: 'file' | 'folder' }>()
</script>

<template>
  <div class="flex items-center gap-2">
    <Folder v-if="tipo === 'folder'" :size="20" />
    <component v-else :is="getIconExtension(nombre)" :size="20" />
    {{ nombre }}
  </div>
</template>
