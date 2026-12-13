import {cards} from "../../lib/catalog.js";
export function getStaticPaths() {
  return cards.map(card => ({params:{id:card.id},props:{card}}));
}
export function GET({props:{card}}) {
  const {id,kind,scenarios,brief,stages,plan_hash,source,sha256}=card;
  return Response.json({id,kind,scenarios,brief,stages,case:card.case,plan_hash,source,source_sha256:sha256});
}
