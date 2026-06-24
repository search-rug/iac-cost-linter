import re
from typing import List
import logging

from checkov.common.models.enums import CheckResult, CheckCategories
from checkov.cloudformation.checks.resource.base_resource_check import BaseResourceCheck


def extract_values(value):
  if isinstance(value, str):
    return [value]
  if isinstance(value, list):
    result = []
    for item in value:
      result.extend(extract_values(item))
    return result
  if isinstance(value, dict):
    result = []
    for v in value.values():
      result.extend(extract_values(v))
    return result
  return []


def is_old_instance_type(it):
  if not isinstance(it, str):
    return
  return re.search(r't2|m3|m4|c4|t3\b|m5|r4|r5|g4dn|c5|gp2', it) != None


class OldGeneration(BaseResourceCheck):
  def __init__(self):
    name = "Ensure instances do not use old generation instance classes to save cost"
    id = "CKV_AWS_807"
    supported_resources = ["AWS::EC2::Instance", "AWS::SageMaker::NotebookInstance", "AWS::RDS::DBInstance",
                           "AWS::AutoScaling::LaunchConfiguration", "AWS::Batch::ComputeEnvironment", "AWS::DataPipeline::Pipeline", "AWS::EC2::LaunchTemplate", "AWS::OpenSearchService::Domain"]
    categories = [CheckCategories.CONVENTION]
    guideline = "https://search-rug.github.io/iac-cost-patterns/old-generation/"
    super().__init__(name=name, id=id, categories=categories,
                     supported_resources=supported_resources, guideline=guideline)

  def scan_resource_conf(self, conf):
    resource_type = conf.get('Type')
    properties = conf.get('Properties')
    instance_type_prop = None

    if resource_type is not None and properties is not None:
      if resource_type == "AWS::EC2::Instance" or resource_type == "AWS::SageMaker::NotebookInstance" or resource_type == "AWS::AutoScaling::LaunchConfiguration":
        instance_type_prop = "InstanceType"
      elif resource_type == "AWS::RDS::DBInstance":
        instance_type_prop = "DBInstanceClass"
      elif resource_type == "AWS::Batch::ComputeEnvironment":
        compute_resources = properties.get("ComputeResources", {})
        if not compute_resources:
          return
        instance_types = compute_resources.get("InstanceTypes", [])
        if isinstance(instance_types, str):
          instance_types = [instance_types]
        self.evaluated_keys = ["Properties/ComputeResources/InstanceTypes"]
        if not instance_types:
          return
        for instance_type in instance_types:
          if is_old_instance_type(instance_type):
            return CheckResult.FAILED
        return CheckResult.PASSED
      elif resource_type == "AWS::DataPipeline::Pipeline":
        pipeline_objects = properties.get("PipelineObjects", [])
        if not pipeline_objects:
          return
        self.evaluated_keys = ["Properties/PipelineObjects"]
        for pipeline_object in pipeline_objects:
          fields = pipeline_object.get("Fields", [])
          for field in fields:
            key = field.get("Key")
            if key in ["coreInstanceType", "masterInstanceType", "taskInstanceType", "instanceType"]:
              instance_type = field.get("StringValue")
              if is_old_instance_type(instance_type):
                return CheckResult.FAILED
        return CheckResult.PASSED

      elif resource_type == "AWS::EC2::LaunchTemplate":
        launch_template_data = properties.get("LaunchTemplateData", {})
        if not launch_template_data:
          return
        block_device_mappings = launch_template_data.get(
          "BlockDeviceMappings", [])
        if not block_device_mappings:
          return
        for block_device_mappings in launch_template_data.get("BlockDeviceMappings", []):
          if not block_device_mappings:
            return
          ebs = block_device_mappings.get("Ebs", {})
          if not ebs:
            continue
          volume_type = ebs.get("VolumeType")
          if not isinstance(volume_type, str):
            continue
          if not volume_type or is_old_instance_type(volume_type):
            return CheckResult.FAILED
        return CheckResult.PASSED
      elif resource_type == "AWS::OpenSearchService::Domain":
        ebs_options = properties.get("EBSOptions", {})
        if not ebs_options:
          return
        volume_type = ebs_options.get("VolumeType")
        if not volume_type or is_old_instance_type(volume_type):
          return CheckResult.FAILED
        return CheckResult.PASSED

      instance_type = properties.get(instance_type_prop)

      if not instance_type:
        return

      if not instance_type_prop:
        return
      self.evaluated_keys = [f"Properties/{instance_type_prop}"]

      if isinstance(instance_type, dict) and "Fn::Select" in instance_type:
        for val in extract_values(instance_type):
          if is_old_instance_type(val):
            return CheckResult.FAILED
        return CheckResult.PASSED
      if is_old_instance_type(properties.get(instance_type_prop)):
        return CheckResult.FAILED

    return CheckResult.PASSED


check = OldGeneration()
