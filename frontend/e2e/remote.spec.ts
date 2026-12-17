import { test, expect } from "@playwright/test";
test("login, pairing, actual ECP commands, routine, offline", async ({
  page,
  context,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await page.getByLabel("Usuario").fill("qa");
  await page.getByLabel("Contraseña").fill(process.env.TEST_PASSWORD!);
  await button("Entrar").click();
  await button("Añadir por IP").click();
  await page.getByLabel("Nombre").fill("Salón");
  await page.getByLabel("Dirección IPv4").fill("127.0.0.1");
  await page.getByLabel("Sistema de la TV").selectOption("roku");
  await page.getByRole("checkbox").check();
  await button("Vincular").click();
  await expect(button("Subir volumen")).toBeEnabled();
  await expect(button("Ajustes TV")).toBeDisabled();
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(390);
  if (process.env.CAPTURE) await page.screenshot({ path: "/tmp/remote.png" });
  await button("Subir volumen").click();
  await button("YouTube").click();
  const received = async () =>
    await (await page.request.get("/api/received")).json();
  await expect.poll(received).toContain("/launch/42");
  expect(await received()).toContain("/keypress/VolumeUp");
  await button("Asistente").click();
  await page.getByLabel("Orden para Salón").fill("Cambia a HDMI 2");
  await button("Interpretar").click();
  await button("Ejecutar").click();
  await expect.poll(received).toContain("/keypress/InputHDMI2");
  await button("Rutinas").click();
  await page.getByLabel("Nombre").fill("Cine");
  await button("Añadir paso").click();
  await page.getByLabel("Acción").selectOption("home");
  await button("Guardar rutina").click();
  await button("Ejecutar").click();
  await expect.poll(received).toContain("/keypress/Home");
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.reload();
  await expect(button("Subir volumen")).toBeVisible();
  await page.evaluate(() => navigator.serviceWorker.ready.then(() => true));
  await context.setOffline(true);
  await page.reload();
  await expect(page.getByText(/Servidor sin conexión/)).toBeVisible();
});
