"""Lower the Luau AST into the fixed-width register VM."""
from . import ir
from . import vm
from .frontend import parse_file


class CompileError(RuntimeError):
    pass


MULTI_VALUE_EXPRESSIONS = {"AstExprCall", "AstExprVararg", "AstExprVarargs"}
TYPE_ONLY_STATEMENTS = {
    "AstStatTypeAlias",
    "AstStatDeclareFunction",
    "AstStatDeclareClass",
    "AstStatDeclareExternType",
    "AstStatDeclareGlobal",
}


class Label:
    def __init__(self, name):
        self.name = name


class FunctionCompiler:
    def __init__(self, program, body, name="main", params=(), vararg=False, parent=None):
        self.program = program
        self.body = body
        self.parent = parent
        self.proto = ir.Proto(name=name, params=len(params), vararg=vararg, depth=parent.proto.depth + 1 if parent else 0)
        self.instructions = self.proto.instructions
        self.labels = {}
        self.label_id = 0
        self.scopes = [{}]
        self.next_reg = 1
        self.break_labels = []
        self.continue_labels = []
        self.assignment_counts = {}
        self.constant_values = {}
        self.count_assignments(body)
        for param in params:
            self.declare(param)
        for index in range(1, len(params) + 1):
            self.emit(vm.VARARG, index, index)
        for key in (1, 6, 7):
            self.box_key(key)

    def new_label(self, prefix="L"):
        self.label_id += 1
        return Label("%s%d" % (prefix, self.label_id))

    def mark(self, label):
        if label.name in self.labels:
            raise CompileError("duplicate label %s" % label.name)
        self.labels[label.name] = len(self.instructions)

    def reserve(self, count=1):
        if count < 0:
            raise CompileError("negative register allocation")
        first = self.next_reg
        self.next_reg += count
        return first

    def declare(self, name, reg=None):
        if reg is None:
            reg = self.reserve()
        self.scopes[-1][name] = reg
        return reg

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def resolve_free(self, name):
        reg = self.lookup(name)
        if reg is not None:
            return 0, reg
        if self.parent is not None:
            resolved = self.parent.resolve_free(name)
            if resolved is not None:
                depth, reg = resolved
                return depth + 1, reg
        return None

    def add_capture(self, descriptor):
        if descriptor not in self.proto.captures:
            self.proto.captures.append(descriptor)

    def count_assignments(self, node):
        if isinstance(node, dict):
            kind = node.get("type")
            if kind == "AstStatLocal":
                for var in node.get("vars", []):
                    name = var.get("name")
                    self.assignment_counts[name] = self.assignment_counts.get(name, 0) + 1
            elif kind == "AstStatAssign":
                for target in node.get("vars", []):
                    if target.get("type") == "AstExprLocal":
                        name = target["local"]["name"]
                        self.assignment_counts[name] = self.assignment_counts.get(name, 0) + 1
            elif kind == "AstStatCompoundAssign" and node.get("var", {}).get("type") == "AstExprLocal":
                name = node["var"]["local"]["name"]
                self.assignment_counts[name] = self.assignment_counts.get(name, 0) + 1
            elif kind == "AstStatLocalFunction":
                name = node["name"]["name"]
                self.assignment_counts[name] = self.assignment_counts.get(name, 0) + 1
            elif kind == "AstStatFor":
                name = node["var"]["name"]
                self.assignment_counts[name] = self.assignment_counts.get(name, 0) + 1
            elif kind == "AstStatForIn":
                for var in node.get("vars", []):
                    name = var["name"]
                    self.assignment_counts[name] = self.assignment_counts.get(name, 0) + 1
            for value in node.values():
                self.count_assignments(value)
        elif isinstance(node, list):
            for value in node:
                self.count_assignments(value)

    def known_constant(self, name):
        reg = self.lookup(name)
        if reg is not None:
            return self.constant_values.get(reg, (False, None))
        if self.parent is not None:
            return self.parent.known_constant(name)
        return False, None

    def emit_constant(self, target, value):
        if value is None:
            self.emit(vm.LOADNIL, target)
        elif isinstance(value, bool):
            self.emit(vm.LOADTRUE if value else vm.LOADFALSE, target)
        else:
            index = self.program.add_const(self.proto, value)
            self.emit(vm.LOADK, target, index)

    def box_key(self, value):
        if not hasattr(self, "box_keys"):
            self.box_keys = {}
        if value not in self.box_keys:
            reg = self.reserve()
            self.emit_constant(reg, value)
            self.box_keys[value] = reg
        return self.box_keys[value]

    def emit_box_new(self, box_reg, value_reg):
        storage = self.reserve()
        self.emit(vm.NEWTAB, storage)
        self.emit(vm.NEWTAB, box_reg)
        self.emit(vm.SETTAB, storage, box_reg, self.box_key(7))
        self.emit(vm.SETTAB, self.box_key(1), box_reg, self.box_key(6))
        self.emit(vm.SETTAB, value_reg, storage, self.box_key(1))

    def emit_box_get(self, target, box_reg):
        storage = self.reserve()
        index = self.reserve()
        self.emit(vm.GETTAB, storage, box_reg, self.box_key(7))
        self.emit(vm.GETTAB, index, box_reg, self.box_key(6))
        self.emit(vm.GETTAB, target, storage, index)

    def emit_box_set(self, source, box_reg):
        storage = self.reserve()
        index = self.reserve()
        self.emit(vm.GETTAB, storage, box_reg, self.box_key(7))
        self.emit(vm.GETTAB, index, box_reg, self.box_key(6))
        self.emit(vm.SETTAB, source, storage, index)

    def emit(self, op, a=0, b=0, c=0):
        self.instructions.append(ir.Instruction(op, a, b, c))
        return len(self.instructions) - 1

    def jump(self, op, label, a=0, b=None):
        if op == vm.JMP:
            return self.emit(op, label, 0, 0)
        return self.emit(op, a, label, 0)

    def finish(self):
        self.emit(vm.RETURN, 1, 0)
        self.proto.reg_count = self.next_reg + 8
        for ins in self.instructions:
            for attr in ("a", "b", "c"):
                value = getattr(ins, attr)
                if isinstance(value, Label):
                    if value.name not in self.labels:
                        raise CompileError("unresolved label %s" % value.name)
                    setattr(ins, attr, 1 + self.labels[value.name] * 4)
        self.proto.captures.sort(key=lambda item: (
            item[0],
            isinstance(item[1], ir.BoxRef),
            item[1].reg if isinstance(item[1], ir.BoxRef) else item[1],
        ))
        self.proto.capture_slots = {
            descriptor: index + 1 for index, descriptor in enumerate(self.proto.captures)
        }
        for ins in self.instructions:
            if ins.op in (vm.GETUP, vm.SETUP):
                descriptor = (ins.b, ins.c)
                if descriptor not in self.proto.capture_slots:
                    raise CompileError("unresolved capture %r in function %s" % (descriptor, self.proto.name))
                ins.b = self.proto.capture_slots[descriptor]
                ins.c = 0
        return self.proto

    def compile(self):
        self.compile_block(self.body, False)
        return self.finish()

    def compile_block(self, block, scoped=True):
        statements = block if isinstance(block, list) else block.get("body", [])
        if scoped:
            self.scopes.append({})
        try:
            for stat in statements:
                self.compile_stat(stat)
        finally:
            if scoped:
                self.scopes.pop()

    def compile_stat(self, stat):
        kind = stat.get("type")
        if kind == "AstStatLocal":
            self.compile_local(stat)
        elif kind == "AstStatAssign":
            self.compile_assign(stat["vars"], stat["values"])
        elif kind == "AstStatCompoundAssign":
            self.compile_compound(stat)
        elif kind in ("AstStatCall", "AstStatExpr"):
            self.compile_expr(stat["expr"])
        elif kind == "AstStatIf":
            self.compile_if(stat)
        elif kind == "AstStatWhile":
            self.compile_while(stat)
        elif kind == "AstStatRepeat":
            self.compile_repeat(stat)
        elif kind == "AstStatFor":
            self.compile_for(stat)
        elif kind in ("AstStatDo", "AstStatBlock"):
            self.compile_block(stat["body"])
        elif kind == "AstStatReturn":
            self.compile_return(stat.get("list", []))
        elif kind == "AstStatBreak":
            if not self.break_labels:
                raise CompileError("break outside loop")
            self.jump(vm.JMP, self.break_labels[-1])
        elif kind == "AstStatContinue":
            if not self.continue_labels:
                raise CompileError("continue outside loop")
            self.jump(vm.JMP, self.continue_labels[-1])
        elif kind in TYPE_ONLY_STATEMENTS:
            return
        elif kind == "AstStatLocalFunction":
            self.compile_local_function(stat)
        elif kind == "AstStatFunction":
            self.compile_function_stat(stat)
        elif kind == "AstStatForIn":
            self.compile_for_in(stat)
        else:
            raise CompileError("unsupported statement %s" % kind)

    def compile_local(self, stat):
        names = [v["name"] for v in stat["vars"]]
        targets = [self.reserve() for _ in names]
        loop_local = bool(self.break_labels)
        values = stat.get("values", [])
        result_regs = self.compile_values(values, len(names), expand_last=True)
        for i, name in enumerate(names):
            target = targets[i]
            binding = ir.BoxRef(target) if loop_local else target
            self.scopes[-1][name] = binding
            source = result_regs[i] if i < len(result_regs) else None
            if not loop_local and self.assignment_counts.get(name) == 1:
                if i >= len(values):
                    self.constant_values[target] = (True, None)
                else:
                    value_node = values[i]
                    value_kind = value_node.get("type")
                    if value_kind in ("AstExprConstantNumber", "AstExprConstantString"):
                        self.constant_values[target] = (True, value_node["value"])
                    elif value_kind in ("AstExprConstantBoolean", "AstExprConstantBool"):
                        self.constant_values[target] = (True, value_node["value"])
                    elif value_kind == "AstExprConstantNil":
                        self.constant_values[target] = (True, None)
            if loop_local:
                if source is None:
                    source = self.reserve()
                    self.emit(vm.LOADNIL, source)
                self.emit_box_new(target, source)
            elif source is None:
                self.emit(vm.LOADNIL, target)
            elif source != target:
                self.emit(vm.MOVE, target, source)

    def compile_values(self, values, target_count, expand_last=False):
        if not values:
            return []
        result = []
        for index, value in enumerate(values):
            is_last = index == len(values) - 1
            kind = value.get("type")
            is_vararg = kind in ("AstExprVararg", "AstExprVarargs")
            expand = expand_last and is_last and target_count > len(values) and (kind == "AstExprCall" or is_vararg)
            if is_vararg and expand:
                needed = target_count - index
                for result_index in range(1, needed + 1):
                    extra = self.reserve()
                    self.emit(vm.VARARG, extra, self.proto.params + result_index)
                    result.append(extra)
                continue
            reg = self.compile_expr(value, multi=expand)
            result.append(reg)
            if expand:
                needed = target_count - index
                for result_index in range(2, needed + 1):
                    extra = self.reserve()
                    self.emit(vm.GETRET, extra, result_index)
                    result.append(extra)
        return result

    def compile_assign(self, targets, values):
        result = self.compile_values(values, len(targets), expand_last=True)
        for index, target in enumerate(targets):
            source = result[index] if index < len(result) else None
            self.assign_target(target, source)

    def assign_target(self, target, source):
        kind = target.get("type")
        if kind == "AstExprLocal":
            name = target["local"]["name"]
            reg = self.lookup(name)
            if source is None:
                source = self.reserve()
                self.emit(vm.LOADNIL, source)
            if isinstance(reg, ir.BoxRef):
                self.emit_box_set(source, reg.reg)
                return
            if reg is not None:
                if reg != source:
                    self.emit(vm.MOVE, reg, source)
                return
            free = self.resolve_free(name)
            if free is not None:
                depth, parent_reg = free
                self.add_capture((depth, parent_reg))
                self.emit(vm.SETUP, source, depth, parent_reg)
                return
            self.emit(self.program.global_op(name, write=True), source)
            return
        if kind == "AstExprGlobal":
            if source is None:
                source = self.reserve()
                self.emit(vm.LOADNIL, source)
            self.emit(self.program.global_op(target["global"], write=True), source)
            return
        if kind in ("AstExprIndexName", "AstExprIndexExpr"):
            table = self.compile_expr(target["expr"])
            if kind == "AstExprIndexName":
                key = self.compile_expr({"type": "AstExprConstantString", "value": target["index"]})
            else:
                key = self.compile_expr(target["index"])
            if source is None:
                source = self.reserve()
                self.emit(vm.LOADNIL, source)
            self.emit(vm.SETTAB, source, table, key)
            return
        raise CompileError("unsupported assignment target %s" % kind)

    def compile_compound(self, stat):
        target = stat["var"]
        op = stat["op"]
        if target.get("type") in ("AstExprIndexName", "AstExprIndexExpr"):
            table = self.compile_expr(target["expr"])
            if target.get("type") == "AstExprIndexName":
                key = self.compile_expr({"type": "AstExprConstantString", "value": target["index"]})
            else:
                key = self.compile_expr(target["index"])
            current = self.reserve()
            self.emit(vm.GETTAB, current, table, key)
            right = self.compile_expr(stat["value"])
            self.emit(self.binary_opcode(op), current, current, right)
            self.emit(vm.SETTAB, current, table, key)
            return
        if target.get("type") != "AstExprLocal":
            self.compile_assign([target], [{"type": "AstExprBinary", "op": op, "left": target, "right": stat["value"]}])
            return
        name = target["local"]["name"]
        reg = self.lookup(name)
        if isinstance(reg, ir.BoxRef):
            current = self.reserve()
            self.emit_box_get(current, reg.reg)
            right = self.compile_expr(stat["value"])
            self.emit(self.binary_opcode(op), current, current, right)
            self.emit_box_set(current, reg.reg)
            return
        if reg is None:
            free = self.resolve_free(name)
            if free is None:
                self.compile_assign([target], [{"type": "AstExprBinary", "op": op, "left": target, "right": stat["value"]}])
                return
            depth, parent_reg = free
            self.add_capture((depth, parent_reg))
            reg = self.reserve()
            self.emit(vm.GETUP, reg, depth, parent_reg)
            right = self.compile_expr(stat["value"])
            self.emit(self.binary_opcode(op), reg, reg, right)
            self.emit(vm.SETUP, reg, depth, parent_reg)
            return
        right = self.compile_expr(stat["value"])
        self.emit(self.binary_opcode(op), reg, reg, right)

    def compile_if(self, stat):
        end = self.new_label("if_end")
        otherwise = self.new_label("else") if stat.get("elsebody") else end
        condition = self.compile_expr(stat["condition"])
        self.jump(vm.JMPIFNOT, otherwise, condition)
        self.compile_block(stat["thenbody"])
        elsebody = stat.get("elsebody")
        if elsebody:
            self.jump(vm.JMP, end)
            self.mark(otherwise)
            if isinstance(elsebody, dict) and elsebody.get("type") == "AstStatIf":
                self.compile_if(elsebody)
            else:
                self.compile_block(elsebody)
        self.mark(end)

    def compile_while(self, stat):
        start = self.new_label("while")
        end = self.new_label("while_end")
        self.mark(start)
        condition = self.compile_expr(stat["condition"])
        self.jump(vm.JMPIFNOT, end, condition)
        self.break_labels.append(end)
        self.continue_labels.append(start)
        try:
            self.compile_block(stat["body"])
        finally:
            self.break_labels.pop()
            self.continue_labels.pop()
        self.jump(vm.JMP, start)
        self.mark(end)

    def compile_repeat(self, stat):
        start = self.new_label("repeat")
        end = self.new_label("repeat_end")
        condition_label = self.new_label("repeat_condition")
        self.mark(start)
        self.scopes.append({})
        self.break_labels.append(end)
        self.continue_labels.append(condition_label)
        try:
            self.compile_block(stat["body"], scoped=False)
            self.mark(condition_label)
            condition = self.compile_expr(stat["condition"])
            self.jump(vm.JMPIFNOT, start, condition)
        finally:
            self.break_labels.pop()
            self.continue_labels.pop()
            self.scopes.pop()
        self.mark(end)

    def compile_for(self, stat):
        var_name = stat["var"]["name"]
        control_reg = self.reserve()
        box_reg = self.reserve()
        var_ref = ir.BoxRef(box_reg)
        self.scopes.append({})
        try:
            initial = self.compile_expr(stat["from"])
            self.emit(vm.MOVE, control_reg, initial)
            limit = self.compile_expr(stat["to"])
            step = self.compile_expr(stat.get("step") or {"type": "AstExprConstantNumber", "value": 1})
            self.scopes[-1][var_name] = var_ref
            start = self.new_label("for")
            negative_check = self.new_label("for_negative")
            body_label = self.new_label("for_body")
            increment = self.new_label("for_increment")
            end = self.new_label("for_end")
            zero = self.compile_expr({"type": "AstExprConstantNumber", "value": 0})
            self.mark(start)
            tmp = self.reserve()
            self.emit(vm.LT, tmp, zero, step)
            self.jump(vm.JMPIFNOT, negative_check, tmp)
            self.emit(vm.LT, tmp, limit, control_reg)
            self.jump(vm.JMPIF, end, tmp)
            self.jump(vm.JMP, body_label)
            self.mark(negative_check)
            self.emit(vm.LT, tmp, step, zero)
            self.jump(vm.JMPIFNOT, end, tmp)
            self.emit(vm.LT, tmp, control_reg, limit)
            self.jump(vm.JMPIF, end, tmp)
            self.mark(body_label)
            self.emit_box_new(box_reg, control_reg)
            self.break_labels.append(end)
            self.continue_labels.append(increment)
            try:
                self.compile_block(stat["body"])
            finally:
                self.break_labels.pop()
                self.continue_labels.pop()
            self.mark(increment)
            self.emit(vm.ADD, control_reg, control_reg, step)
            self.jump(vm.JMP, start)
            self.mark(end)
        finally:
            self.scopes.pop()

    def compile_for_in(self, stat):
        values = self.compile_values(stat.get("values", []), 3, expand_last=True)
        while len(values) < 3:
            values.append(self.reserve())
            self.emit(vm.LOADNIL, values[-1])
        iterator, state, control = values[:3]
        names = [var["name"] for var in stat["vars"]]
        self.scopes.append({})
        try:
            variables = [self.reserve() for _ in names]
            for name, variable in zip(names, variables):
                self.scopes[-1][name] = ir.BoxRef(variable)
            start = self.new_label("forin")
            end = self.new_label("forin_end")
            nil_reg = self.reserve()
            self.emit(vm.LOADNIL, nil_reg)
            self.mark(start)
            base = self.reserve(3)
            self.emit(vm.MOVE, base, iterator)
            self.emit(vm.MOVE, base + 1, state)
            self.emit(vm.MOVE, base + 2, control)
            self.emit(vm.CALLM, base, base, 2)
            self.emit(vm.MOVE, control, base)
            condition = self.reserve()
            self.emit(vm.EQ, condition, base, nil_reg)
            self.jump(vm.JMPIF, end, condition)
            for index, variable in enumerate(variables, 1):
                value = self.reserve()
                self.emit(vm.GETRET, value, index)
                self.emit_box_new(variable, value)
            self.break_labels.append(end)
            self.continue_labels.append(start)
            try:
                self.compile_block(stat["body"])
            finally:
                self.break_labels.pop()
                self.continue_labels.pop()
            self.jump(vm.JMP, start)
            self.mark(end)
        finally:
            self.scopes.pop()

    def compile_local_function(self, stat):
        name = stat["name"]["name"]
        if self.break_labels:
            box_reg = self.reserve()
            self.scopes[-1][name] = ir.BoxRef(box_reg)
            nil = self.reserve()
            self.emit(vm.LOADNIL, nil)
            self.emit_box_new(box_reg, nil)
            target = self.reserve()
            self.compile_function_value(stat["func"], target, name)
            self.emit_box_set(target, box_reg)
            return
        target = self.declare(name)
        self.compile_function_value(stat["func"], target, name)

    def compile_function_stat(self, stat):
        target = self.reserve()
        self.compile_function_value(stat["func"], target, "anonymous")
        self.assign_target(stat["name"], target)

    def compile_function_value(self, node, target, name):
        params = []
        if node.get("self") is not None:
            params.append(node["self"]["name"])
        params.extend(arg["name"] for arg in node.get("args", []))
        index = len(self.program.protos)
        self.program.protos.append(None)
        child = FunctionCompiler(
            self.program,
            node["body"],
            name=name,
            params=params,
            vararg=bool(node.get("vararg")),
            parent=self,
        )
        compiled = child.compile()
        for depth, parent_reg in compiled.captures:
            if depth > 1:
                self.add_capture((depth - 1, parent_reg))
        self.program.protos[index] = compiled
        site = len(self.program.closure_sites) + 1
        self.program.closure_sites[site] = {
            "parent": self.proto,
            "captures": list(compiled.captures),
        }
        self.emit(vm.CLOSUREX, target, index + 1, site)
        return target

    def compile_return(self, values):
        if not values:
            self.emit(vm.RETURN, 1, 0)
            return
        if len(values) == 1 and values[0].get("type") in ("AstExprVararg", "AstExprVarargs"):
            self.emit(vm.RETURNVARARG, self.proto.params + 1)
            return
        if len(values) == 1 and values[0].get("type") == "AstExprCall":
            self.compile_expr(values[0], multi=True)
            self.emit(vm.RETURNRESULTS)
            return
        last = values[-1]
        last_kind = last.get("type")
        if last_kind in ("AstExprVararg", "AstExprVarargs", "AstExprCall"):
            prefix = [self.compile_expr(value) for value in values[:-1]]
            base = self.reserve(len(prefix))
            for index, source in enumerate(prefix):
                if source != base + index:
                    self.emit(vm.MOVE, base + index, source)
            if last_kind in ("AstExprVararg", "AstExprVarargs"):
                if not prefix:
                    self.emit(vm.RETURNVARARG, self.proto.params + 1)
                else:
                    self.emit(vm.RETURNMIXED, base, len(prefix), self.proto.params + 1)
            else:
                self.compile_expr(last, multi=True)
                if not prefix:
                    self.emit(vm.RETURNRESULTS)
                else:
                    self.emit(vm.RETURNCALL, base, len(prefix))
            return
        compiled = [self.compile_expr(value) for value in values]
        base = self.reserve(len(compiled))
        for index, source in enumerate(compiled):
            if source != base + index:
                self.emit(vm.MOVE, base + index, source)
        self.emit(vm.RETURN, base, len(compiled))

    def binary_opcode(self, op):
        opcodes = {
            "Add": vm.ADD,
            "Sub": vm.SUB,
            "Mul": vm.MUL,
            "Div": vm.DIV,
            "FloorDiv": vm.FLOORDIV,
            "Mod": vm.MOD,
            "Pow": vm.POW,
            "Concat": vm.CONCAT,
            "CompareLt": vm.LT,
            "CompareLe": vm.LE,
            "CompareEq": vm.EQ,
        }
        if op not in opcodes:
            raise CompileError("unsupported binary operator %s" % op)
        return opcodes[op]

    def compile_expr(self, node, target=None, multi=False):
        kind = node.get("type")
        if target is None:
            target = self.reserve()
        if kind == "AstExprConstantNumber" or kind == "AstExprConstantString":
            index = self.program.add_const(self.proto, node["value"])
            self.emit(vm.LOADK, target, index)
        elif kind in ("AstExprConstantBoolean", "AstExprConstantBool"):
            self.emit(vm.LOADTRUE if node["value"] else vm.LOADFALSE, target)
        elif kind == "AstExprConstantNil":
            self.emit(vm.LOADNIL, target)
        elif kind == "AstExprGlobal":
            self.emit(self.program.global_op(node["global"]), target)
        elif kind == "AstExprLocal":
            name = node["local"]["name"]
            reg = self.lookup(name)
            if isinstance(reg, ir.BoxRef):
                self.emit_box_get(target, reg.reg)
            elif reg is not None:
                if reg != target:
                    self.emit(vm.MOVE, target, reg)
            else:
                found, value = self.known_constant(name)
                if found:
                    self.emit_constant(target, value)
                else:
                    free = self.resolve_free(name)
                    if free is None:
                        self.emit(self.program.global_op(name), target)
                    else:
                        depth, parent_reg = free
                        self.add_capture((depth, parent_reg))
                        self.emit(vm.GETUP, target, depth, parent_reg)
        elif kind == "AstExprIndexName" or kind == "AstExprIndexExpr":
            table = self.compile_expr(node["expr"])
            if kind == "AstExprIndexName":
                key = self.compile_expr({"type": "AstExprConstantString", "value": node["index"]})
            else:
                key = self.compile_expr(node["index"])
            self.emit(vm.GETTAB, target, table, key)
        elif kind in ("AstExprGroup", "AstExprTypeAssertion"):
            self.compile_expr(node["expr"], target, multi=False)
        elif kind == "AstExprInterpString":
            self.compile_interp_string(node, target)
        elif kind == "AstExprBinary":
            self.compile_binary(node, target)
        elif kind == "AstExprUnary":
            source = self.compile_expr(node["expr"])
            op = {
                "Negate": vm.NEG,
                "Minus": vm.NEG,
                "Len": vm.LEN,
                "Not": vm.NOT,
            }.get(node["op"])
            if op is None:
                raise CompileError("unsupported unary operator %s" % node["op"])
            self.emit(op, target, source)
        elif kind == "AstExprCall":
            self.compile_call(node, target, multi)
        elif kind == "AstExprTable":
            self.compile_table(node, target)
        elif kind in ("AstExprVararg", "AstExprVarargs"):
            self.emit(vm.VARARG, target, self.proto.params + 1)
        elif kind == "AstExprFunction":
            self.compile_function_value(node, target, node.get("debugname") or "anonymous")
        elif kind == "AstExprIfElse":
            self.compile_if_expr(node, target)
        else:
            raise CompileError("unsupported expression %s" % kind)
        return target

    def compile_interp_string(self, node, target):
        strings = node.get("strings", [])
        expressions = node.get("expressions", [])
        if not strings:
            self.emit(vm.LOADNIL, target)
            return
        self.compile_expr({"type": "AstExprConstantString", "value": strings[0]}, target)
        for index, expression in enumerate(expressions, 1):
            value = self.compile_expr(expression, multi=False)
            self.emit(vm.TOSTRING, value, value)
            self.emit(vm.CONCAT, target, target, value)
            literal = self.compile_expr({
                "type": "AstExprConstantString",
                "value": strings[index] if index < len(strings) else "",
            })
            self.emit(vm.CONCAT, target, target, literal)

    def compile_binary(self, node, target):
        op = node["op"]
        if op in ("And", "Or"):
            end = self.new_label("logic_end")
            self.compile_expr(node["left"], target)
            if op == "And":
                self.jump(vm.JMPIFNOT, end, target)
            else:
                self.jump(vm.JMPIF, end, target)
            self.compile_expr(node["right"], target)
            self.mark(end)
            return
        left = self.compile_expr(node["left"])
        right = self.compile_expr(node["right"])
        if op == "CompareNe":
            self.emit(vm.EQ, target, left, right)
            self.emit(vm.NOT, target, target)
            return
        if op == "CompareGt":
            self.emit(vm.LT, target, right, left)
            return
        if op == "CompareGe":
            self.emit(vm.LE, target, right, left)
            return
        self.emit(self.binary_opcode(op), target, left, right)

    def compile_if_expr(self, node, target):
        end = self.new_label("ifexpr_end")
        otherwise = self.new_label("ifexpr_else")
        condition = self.compile_expr(node["condition"])
        self.jump(vm.JMPIFNOT, otherwise, condition)
        self.compile_expr(node.get("trueExpr") or {"type": "AstExprConstantNil"}, target)
        self.jump(vm.JMP, end)
        self.mark(otherwise)
        self.compile_expr(node.get("falseExpr") or {"type": "AstExprConstantNil"}, target)
        self.mark(end)

    def compile_call(self, node, target, multi=False):
        args = node.get("args", [])
        dynamic_tail = bool(args) and args[-1].get("type") in MULTI_VALUE_EXPRESSIONS
        method = bool(node.get("self"))
        if method:
            function_node = node["func"]
            receiver = self.compile_expr(function_node["expr"])
            if function_node.get("type") == "AstExprIndexName":
                key = self.compile_expr({"type": "AstExprConstantString", "value": function_node["index"]})
            else:
                key = self.compile_expr(function_node["index"])
            method_reg = self.reserve()
            self.emit(vm.GETTAB, method_reg, receiver, key)
            base = self.reserve(len(args) + 2)
            self.emit(vm.MOVE, base, method_reg)
            self.emit(vm.MOVE, base + 1, receiver)
            first_arg = 2
            fixed_count = 1
        else:
            base = self.reserve(len(args) + 1)
            function = self.compile_expr(node["func"])
            self.emit(vm.MOVE, base, function)
            first_arg = 1
            fixed_count = 0
        for index, arg in enumerate(args):
            arg_target = base + first_arg + index
            if dynamic_tail and index == len(args) - 1:
                self.compile_expr(arg, arg_target, multi=True)
                if arg.get("type") in ("AstExprVararg", "AstExprVarargs"):
                    self.emit(vm.PACKVARARG, self.proto.params + 1)
                self.emit(vm.CALLTAIL, base, len(args) - 1 + fixed_count)
            else:
                self.compile_expr(arg, arg_target)
        if not dynamic_tail:
            count = len(args) + fixed_count
            if multi or count > 3:
                self.emit(vm.CALLM, base, base, count)
            else:
                self.emit({0: vm.CALL0, 1: vm.CALL1, 2: vm.CALL2, 3: vm.CALL3}[count], base)
        if target != base:
            self.emit(vm.MOVE, target, base)

    def compile_table(self, node, target):
        items = list(node.get("items", []))
        shape_id = len(self.program.table_shapes)
        self.program.table_shapes.append(items)
        self.emit(vm.NEWTABX, target, shape_id)
        array_index = 1
        for item_index, item in enumerate(items):
            kind = item.get("kind")
            value_node = item["value"]
            if kind in ("record", "general"):
                key = self.compile_expr(item["key"])
                value = self.compile_expr(value_node)
                self.emit(vm.SETTAB, value, target, key)
                continue
            if kind != "item":
                raise CompileError("unsupported table item %s" % kind)
            expand = item_index == len(items) - 1 and value_node.get("type") in MULTI_VALUE_EXPRESSIONS
            if expand:
                if value_node.get("type") == "AstExprCall":
                    self.compile_expr(value_node, multi=True)
                else:
                    self.emit(vm.PACKVARARG, self.proto.params + 1)
                self.emit(vm.TABLEAPPEND, target, array_index)
            else:
                value = self.compile_expr(value_node)
                key = self.reserve()
                self.emit_constant(key, array_index)
                self.emit(vm.SETTAB, value, target, key)
                array_index += 1


def compile_ast(root):
    program = ir.Program()
    program.protos.append(None)
    compiler = FunctionCompiler(program, root)
    program.protos[0] = compiler.compile()
    program.root = 0
    return program


def compile_file(path, luau_ast=None):
    return compile_ast(parse_file(path, luau_ast))
