class ControllerResult:
    """the Controller result is represent for switch compare result before & after test"""

    def __init__(self,controller_type):
        self.controller_type = controller_type
        self.collection_status = "available"
        self.collection_errors = []
        self.observability_limits = {}
        self.comparison_skipped = False
        self.switch_change:tuple = ('unchange', '', '')
        self.port_change:tuple  = ('unchange', '', '')
        self.link_change:tuple  = ('unchange', '', '')
        self.host_change:tuple  = ('unchange', '', '')

        self.flow_length_change:tuple = ('unchange', '', '')
        self.group_length_change:tuple = ('unchange', '', '')
        self.meter_length_change:tuple = ('unchange', '', '')
        self.flow_length_in_storage_change:tuple = ('unchange', '', '')
        self.group_length_in_storage_change:tuple = ('unchange', '', '')
        self.meter_length_in_storage_change:tuple = ('unchange', '', '')
        self.switches_change:tuple = ('unchange', '', '')

    def clear_observability_limits(self):
        self.observability_limits = {}

    def mark_observability_limit(self, field, reason):
        self.observability_limits[field] = reason
        setattr(self, field, ("unsupported", "observability_limit", reason))

    def _field_is_observability_limited(self, field):
        value = getattr(self, field, None)
        return field in self.observability_limits or (
            isinstance(value, tuple) and len(value) > 0 and value[0] == "unsupported"
        )

    def _field_is_comparable(self, other, field):
        return (
            not self._field_is_observability_limited(field)
            and not other._field_is_observability_limited(field)
        )
    
    def to_str(self):
        print("collection status: {}".format(self.collection_status))
        if self.collection_errors:
            print("collection errors: {}".format(self.collection_errors))
        if self.observability_limits:
            print("observability limits: {}".format(self.observability_limits))
        print("comparison skipped: {}".format(self.comparison_skipped))
        print("1.switch change: {}".format(self.switch_change))
        print("2.port change: {}".format(self.port_change))
        print("3.link change: {}".format(self.link_change))
        print("4.host change: {}".format(self.host_change))
        print("5.flow length change: {}".format(self.flow_length_change))
        print("6.group length change: {}".format(self.group_length_change))
        print("7.meter length change: {}".format(self.meter_length_change))
        print("8.flow length in storage change: {}".format(self.flow_length_in_storage_change))
        print("9.group length in storage change: {}".format(self.group_length_in_storage_change))
        print("10.meter length in storage change: {}".format(self.meter_length_in_storage_change))
        print("11.switches ip and port change: {}".format(self.switches_change))

    def to_file(self):
        controller_result = ""
        controller_result = controller_result + "#####################################################\n"
        controller_result = controller_result + "# collection status: {}\n".format(self.collection_status)
        controller_result = controller_result + "# collection errors: {}\n".format(self.collection_errors)
        controller_result = controller_result + "# observability limits: {}\n".format(self.observability_limits)
        controller_result = controller_result + "# comparison skipped: {}\n".format(self.comparison_skipped)
        controller_result = controller_result + "# switch change : {}\n".format(self.switch_change)
        controller_result = controller_result + "# port change: : {}\n".format(self.port_change)
        controller_result = controller_result + "# list change: : {}\n".format(self.link_change)
        controller_result = controller_result + "# host change: : {}\n".format(self.host_change)
        controller_result = controller_result + "# flow change: : {}\n".format(self.flow_length_change)
        controller_result = controller_result + "# group change: : {}\n".format(self.group_length_change)
        controller_result = controller_result + "# meter change: : {}\n".format(self.meter_length_change)
        controller_result = controller_result + "# switches pairs change: : {}\n".format(self.switches_change)
        controller_result = controller_result + "#####################################################\n"
        return controller_result

    def controller_compare(self,other):
        if self.collection_status != "available" or other.collection_status != "available":
            return False
        comparison_fields = (
            "switch_change",
            "port_change",
            "link_change",
            "host_change",
            "flow_length_change",
            "group_length_change",
            "meter_length_change",
            "flow_length_in_storage_change",
            "group_length_in_storage_change",
            "meter_length_in_storage_change",
        )
        for field in comparison_fields:
            if not self._field_is_comparable(other, field):
                continue
            if getattr(self, field) is None or getattr(other, field) is None:
                return False

        if self._field_is_comparable(other, "switch_change") and self.switch_change[0] != other.switch_change[0]:
            return True
        elif self._field_is_comparable(other, "port_change") and self.port_change != other.port_change:
            return True
        elif self._field_is_comparable(other, "link_change") and self.link_change != other.link_change:
            return True
        elif self._field_is_comparable(other, "host_change") and self.host_change != other.host_change:
            return True
        elif self._field_is_comparable(other, "flow_length_change") and (self.flow_length_change[0] != other.flow_length_change[0] or self.flow_length_change[1] != other.flow_length_change[1]):
            return True
        elif self._field_is_comparable(other, "group_length_change") and (self.group_length_change[0] != other.group_length_change[0] or self.group_length_change[1] != other.group_length_change[1]):
            return True
        elif self._field_is_comparable(other, "meter_length_change") and (self.meter_length_change[0] != other.meter_length_change[0] or self.meter_length_change[1] != other.meter_length_change[1]):
            return True
        elif self._field_is_comparable(other, "flow_length_in_storage_change") and (self.flow_length_in_storage_change[0] != other.flow_length_in_storage_change[0] or self.flow_length_in_storage_change[1] != other.flow_length_in_storage_change[1]):
            return True
        elif self._field_is_comparable(other, "group_length_in_storage_change") and (self.group_length_in_storage_change[0] != other.group_length_in_storage_change[0] or self.group_length_in_storage_change[1] != other.group_length_in_storage_change[1]):
            return True
        elif self._field_is_comparable(other, "meter_length_in_storage_change") and (self.meter_length_in_storage_change[0] != other.meter_length_in_storage_change[0] or self.meter_length_in_storage_change[1] != other.meter_length_in_storage_change[1]):
            return True
        else:
            return False
