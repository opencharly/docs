import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import { stages } from './hive.mjs';

export const onRequest = defineRouteMiddleware((context) => {
  const route = context.locals.starlightRoute;
  // The home page's outline would list the headings of the closed README, so it has none.
  if (route.id === '') route.toc = undefined;
  // In the menu a stage's first page is its "Overview"; on a previous or next button it needs the stage's name.
  for (const link of [route.pagination.prev, route.pagination.next]) {
    const stage = stages.find((s) => link?.href === `/${s.id}/`);
    if (stage) link.label = stage.name;
  }
});
