<script setup lang="ts">
import LegalLinks from '@/components/LegalLinks.vue'
</script>

<template>
  <div class="bg-background flex min-h-svh flex-col items-center justify-center gap-6 p-6 md:p-10">
    <div class="w-full max-w-sm">
      <RouterView />
      <LegalLinks class="mt-8 justify-center border-t pt-4" />
    </div>
  </div>
</template>
