from copy import deepcopy


class GISPipeline:
    def __init__(self, plugins):
        self.plugins = sorted(plugins, key=lambda plugin: plugin.order)

    def render_controls(self, context):
        controls = {}
        for plugin in self.plugins:
            controls[plugin.name] = plugin.render_controls(context)
        return controls

    def run(self, context, controls):
        state = dict(context)
        for plugin in self.plugins:
            params = controls.get(plugin.name, {})
            state = plugin.process(state, params)
        return state

