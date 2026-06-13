from checkov.common.models.enums import CheckResult, CheckCategories
from checkov.cloudformation.checks.resource.base_resource_check import BaseResourceCheck


class ExpensiveStorage(BaseResourceCheck):
  def __init__(self):
    name = "Ensure that EBS uses gp3 volume instead of gp2"
    id = "CKV_AWS_808"
    supported_resources = ["AWS::EC2::Volume", "AWS::EC2::Instance",
                           "AWS::EC2::LaunchTemplate", "AWS::ECS::Service", "AWS::AutoScaling::LaunchConfiguration"]
    categories = [CheckCategories.CONVENTION]
    super().__init__(name=name, id=id, categories=categories,
                     supported_resources=supported_resources)

  def scan_resource_conf(self, conf):
    resource_type = conf.get('Type')
    properties = conf.get('Properties', {})

    if resource_type is not None and properties is not None:
      if resource_type == "AWS::EC2::Volume":
        volume_type = properties.get("VolumeType")
        if not volume_type or volume_type == "gp2":
          return CheckResult.FAILED
        return CheckResult.PASSED

      if resource_type == "AWS::EC2::Instance":
        block_device_mappings = properties.get("BlockDeviceMappings", [])
        if not block_device_mappings:
          return
        for block_device_mappings in properties.get("BlockDeviceMappings", []):
          if not block_device_mappings:
            return
          ebs = block_device_mappings.get("Ebs", {})
          if not ebs:
            return
          volume_type = ebs.get("VolumeType")
          if not volume_type or volume_type == "gp2":
            return CheckResult.FAILED
        return CheckResult.PASSED

      if resource_type == "AWS::EC2::LaunchTemplate":
        launch_template_data = properties.get("LaunchTemplateData", {})
        if not launch_template_data:
          return
        for block_device_mappings in launch_template_data.get("BlockDeviceMappings", []):
          if not block_device_mappings:
            return
          ebs = block_device_mappings.get("Ebs", {})
          if not ebs:
            return
          volume_type = ebs.get("VolumeType")
          if not volume_type or volume_type == "gp2":
            return CheckResult.FAILED
        return CheckResult.PASSED

      if resource_type == "AWS::ECS::Service":
        volume_configurations = properties.get("VolumeConfigurations", [])
        if not volume_configurations:
          return
        for volume_configuration in volume_configurations:
          managed_ebs_volume = volume_configuration.get(
            "ManagedEBSVolume", {})
          if not managed_ebs_volume:
            return
          volume_type = managed_ebs_volume.get("VolumeType")
          if not volume_type or volume_type == "gp2":
            return CheckResult.FAILED
        return CheckResult.PASSED

      if resource_type == "AWS::AutoScaling::LaunchConfiguration":
        block_device_mappings = properties.get("BlockDeviceMappings", [])
        if not block_device_mappings:
          return
        for block_device_mapping in block_device_mappings:
          if not block_device_mapping:
            return
          ebs = block_device_mapping.get("Ebs", {})
          if not ebs:
            return
          volume_type = ebs.get("VolumeType")
          if not volume_type or volume_type == "gp2":
            return CheckResult.FAILED
        return CheckResult.PASSED


check = ExpensiveStorage()
