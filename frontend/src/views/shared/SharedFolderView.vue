<script setup lang="ts">
import ItemAcciones from '@/components/items/ItemAcciones.vue'
import ItemNombre from '@/components/items/ItemNombre.vue'
import ItemsBuscador from '@/components/items/ItemsBuscador.vue'
import ItemsPaginacion from '@/components/items/ItemsPaginacion.vue'
import ItemsTabla from '@/components/items/ItemsTabla.vue'
import DescargarSeleccionButton from '@/components/multiple/DescargarSeleccionButton.vue'
import Checkbox from '@/components/ui/checkbox/Checkbox.vue'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import { TableCell, TableRow } from '@/components/ui/table'
import { useListadoItems } from '@/composables/useListadoItems'
import { useSeleccionItems } from '@/composables/useSeleccionItems'
import { useToggleFavoriteMultiple } from '@/queries/useFavoritesQuery'
import { useGetFolderItems } from '@/queries/useItemsQuery'
import {
  downloadFileService,
  formatDateService,
  formatearTamañoService,
} from '@/services/file.services'
import { downloadFolderService } from '@/services/folder.services'
import { useFolderStore } from '@/stores/folder.store'
import { useSelectedStore } from '@/stores/selected.store'
import { Download, Star } from 'lucide-vue-next'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

// Vista común para las subcarpetas de "Compartidos" y "Recibidos"
const route = useRoute()
const router = useRouter()
const folderStore = useFolderStore()
const selectedStore = useSelectedStore()

const idCarpeta = computed(() => route.params.id as string)

const { pagina, limite, busqueda, busquedaDebounced } = useListadoItems(idCarpeta)
const { data: dataItems, isLoading: loadingItems } = useGetFolderItems(
  idCarpeta,
  pagina,
  limite,
  busquedaDebounced,
)
const { todosSeleccionados, seleccionarTodos, estaSeleccionado, toggleSeleccion } =
  useSeleccionItems(() => dataItems.value?.items)
const { toggleFavorite, favoriteState } = useToggleFavoriteMultiple()

const noData = computed(() => !dataItems.value || dataItems.value.total < 1)

function handleNavigationDetallesCarpeta(idCarpeta: string, nombreCarpeta: string) {
  folderStore.setCarpetaActiva(idCarpeta, nombreCarpeta)

  // Mantiene la sección actual (carpetaCompartida o carpetaRecibida)
  router.push({ name: route.name, params: { id: idCarpeta } })
}
</script>

<template>
  <div class="space-y-2">
    <div class="flex items-center flex-wrap justify-between gap-4">
      <ItemsBuscador
        v-model="busqueda"
        class="max-w-73.5"
        :cargando="loadingItems"
        :total="dataItems?.total ?? 0"
      />

      <DescargarSeleccionButton v-if="selectedStore.hayItems" />
    </div>

    <ItemsTabla
      :columnas="['Nombre', 'Propietario', 'Tamaño', 'Fecha Subida', 'Acciones']"
      :cargando="loadingItems"
      :vacio="noData"
      mensaje-vacio="Esta carpeta no tiene contenido."
      :todos-seleccionados="todosSeleccionados"
      @seleccionar-todos="seleccionarTodos"
    >
      <TableRow
        v-for="item in dataItems?.items"
        :key="item.id"
        @click="
          item.tipo === 'folder'
            ? handleNavigationDetallesCarpeta(item.id, item.nombre_original)
            : null
        "
        :class="{ 'hover:cursor-pointer': item.tipo === 'folder' }"
      >
        <TableCell class="cursor-default" @click.stop>
          <div class="flex items-center gap-4">
            <Checkbox
              class="border-neutral-400"
              :model-value="estaSeleccionado(item)"
              @update:model-value="toggleSeleccion(item)"
            />

            <Star
              @click.stop="toggleFavorite(item)"
              :size="20"
              :fill="favoriteState(item) ? 'black' : 'transparent'"
            />
          </div>
        </TableCell>

        <TableCell class="font-medium">
          <ItemNombre :nombre="item.nombre_original" :tipo="item.tipo" />
        </TableCell>

        <TableCell class="font-medium">
          {{ item.nombre_usuario }}
        </TableCell>

        <TableCell class="font-medium">
          {{ item.tipo === 'file' ? formatearTamañoService(item.tamaño_bytes) : '-' }}
        </TableCell>

        <TableCell class="font-medium">
          {{ formatDateService(item.fecha_creacion) }}
        </TableCell>

        <TableCell>
          <ItemAcciones>
            <DropdownMenuItem
              class="hover:cursor-pointer"
              @click="
                item.tipo === 'folder'
                  ? downloadFolderService(item.id, item.nombre_original)
                  : downloadFileService(item.id, item.nombre_original)
              "
            >
              <Download />
              Descargar
            </DropdownMenuItem>
          </ItemAcciones>
        </TableCell>
      </TableRow>
    </ItemsTabla>
  </div>

  <ItemsPaginacion
    v-model="pagina"
    :total="dataItems?.total ?? 0"
    :limite="dataItems?.limite ?? limite"
  />
</template>
