<script setup lang="ts">
import Button from '@/components/ui/button/Button.vue'
import Spinner from '@/components/ui/spinner/Spinner.vue'
import { downloadMultipleService } from '@/services/multiple.services'
import { useDownloadStore } from '@/stores/download.store'
import { useSelectedStore } from '@/stores/selected.store'
import { Download } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

const selectedStore = useSelectedStore()
const downloadStore = useDownloadStore()

async function descargarSeleccion() {
  try {
    if (selectedStore.hayItems) {
      await downloadMultipleService(selectedStore.itemsSeleccionados)
    } else {
      toast.error('Selecciona items')
    }
  } catch {
  } finally {
    selectedStore.reset()
  }
}
</script>

<template>
  <Button
    variant="outline"
    class="cursor-pointer"
    @click="descargarSeleccion"
    :disabled="downloadStore.descargandoMultiple"
  >
    <Spinner v-if="downloadStore.descargandoMultiple" />
    <Download v-else />
    {{ downloadStore.descargandoMultiple ? 'Descargando...' : 'Descargar' }}
  </Button>
</template>
