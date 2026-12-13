<script setup lang="ts">
import { ArrowLeft } from 'lucide-vue-next'
import { useTemplateRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import LegalLinks from '@/components/LegalLinks.vue'
import { useAuthStore } from '@/stores/auth.store'

const route = useRoute()
const authStore = useAuthStore()
const heading = useTemplateRef<HTMLHeadingElement>('heading')

watch(
  () => route.meta.legalTitle,
  () => heading.value?.focus({ preventScroll: true }),
  { flush: 'post' },
)
</script>

<template>
  <div class="mx-auto flex min-h-svh max-w-3xl flex-col px-6 sm:px-10">
    <header class="border-b py-5">
      <RouterLink
        :to="{ name: authStore.logueado ? 'archivos' : 'login' }"
        class="inline-flex items-center gap-2 rounded-sm text-sm font-medium underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-4"
      >
        <ArrowLeft aria-hidden="true" class="size-4" />
        Volver a Zetta
      </RouterLink>
    </header>

    <main class="flex-1 py-10 sm:py-14" aria-labelledby="legal-title">
      <h1 id="legal-title" ref="heading" tabindex="-1" class="text-3xl font-semibold sm:text-4xl">
        {{ route.meta.legalTitle }}
      </h1>
      <article class="mt-6 space-y-7 text-sm/7 sm:text-base/7">
        <RouterView />
      </article>
    </main>

    <LegalLinks class="border-t py-5" />
  </div>
</template>
