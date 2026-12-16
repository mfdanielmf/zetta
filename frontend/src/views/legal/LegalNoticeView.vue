<template>
  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Titular y contacto</h2>
    <p>
      El titular de Zetta Drive es Daniel Martínez Fernández. Puedes contactar con él en
      <a href="mailto:mfdanielmf@gmail.com" class="underline">mfdanielmf@gmail.com</a>.
    </p>
  </section>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Sobre Zetta</h2>
    <p>
      Zetta Drive es una demo académica de acceso público y gratuito. Permite subir, organizar y
      descargar archivos, así como compartirlos con otros usuarios registrados.
    </p>
  </section>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Código y contenidos</h2>
    <p>
      El código fuente de Zetta se distribuye bajo la
      <a href="https://github.com/mfdanielmf/zetta/blob/main/LICENSE" class="underline">
        licencia MIT</a
      >. La licencia del código no se extiende a los archivos que suben los usuarios.
    </p>
    <p>Sube o comparte únicamente archivos que tengas derecho a utilizar y compartir.</p>
  </section>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Privacidad y cookies</h2>
    <p>
      Consulta cómo se tratan los datos personales en la
      <RouterLink :to="{ name: 'privacidad' }" class="underline">política de privacidad</RouterLink>
      y qué información guarda el navegador en la
      <RouterLink :to="{ name: 'cookies' }" class="underline">política de cookies</RouterLink>.
    </p>
  </section>
</template>
