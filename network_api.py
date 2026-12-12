"""Read-only semantic network endpoints, registered on the existing API blueprint."""

from flask import current_app, jsonify, request

from models.diagnosis import InputValidationError


BASE_PARAMETERS = {"types", "relations", "patient_id", "encounter_id"}


def register_network_routes(api):
    def service():
        return current_app.extensions["semantic_network_service"]

    def graph(extra=()):
        if set(request.args) - BASE_PARAMETERS - set(extra):
            raise InputValidationError("query", "Неизвестный параметр запроса сети.")
        for name in request.args:
            if len(request.args.getlist(name)) != 1 or len(request.args[name]) > 200:
                raise InputValidationError(name)
        options = {k: request.args[k] for k in ("patient_id", "encounter_id") if k in request.args}
        built = service().build_graph(**options)
        filters = {k: request.args[k].split(',') if request.args[k] else []
                   for k in ("types", "relations") if k in request.args}
        return service().filter_graph(built, **filters)

    @api.get("/network")
    def network_graph():
        result = graph({"focus", "depth"})
        if "depth" in request.args:
            raw = request.args["depth"]
            if not raw.isascii() or not raw.isdigit() or len(raw) > 2 or not 0 <= int(raw) <= 3:
                raise InputValidationError("depth", "Глубина должна быть целым числом от 0 до 3.")
        if "focus" in request.args:
            result = service().related_objects(result, request.args["focus"], int(request.args.get("depth", "1")))
        return jsonify(service().serialize(result))

    @api.get("/network/nodes/<path:ident>")
    def network_node(ident):
        return jsonify(service().node_info(graph(), ident))

    @api.get("/network/neighbors")
    def network_neighbors():
        return jsonify(service().neighbors(graph({"node", "direction"}), request.args.get("node"),
                                           request.args.get("direction", "both")))

    @api.get("/network/search")
    def network_search():
        return jsonify(items=service().search(graph({"q"}), request.args.get("q", "")))

    @api.get("/network/path")
    def network_path():
        built = graph({"source", "target", "direction"})
        result = service().find_path(built, request.args.get("source"), request.args.get("target"),
                                     request.args.get("direction", "both"))
        if result["found"]:
            result["graph"] = service().serialize(built.subgraph(result["node_ids"]).copy())
        return jsonify(result)
