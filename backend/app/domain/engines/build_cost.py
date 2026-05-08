from __future__ import annotations

from pydantic import BaseModel

from app.domain.models.schemas import NormalizedProjectInput


PV_MODULE_UNIT_COST_RMB_PER_W = 1.10
PV_INVERTER_UNIT_COST_RMB_PER_W = 0.30
PV_SUPPORT_UNIT_COST_RMB_PER_W = 0.18
PV_CARPORT_STEEL_UNIT_COST_RMB_PER_W = 0.0
PV_BRIDGE_UNIT_COST_RMB_PER_W = 0.10
PV_COMBINER_UNIT_COST_RMB_PER_W = 0.10
PV_TRANSFORMER_UNIT_COST_RMB_PER_W = 0.0
PV_SVG_UNIT_COST_RMB_PER_W = 0.0
PV_CABLE_UNIT_COST_RMB_PER_W = 0.0
PV_PRIMARY_UNIT_COST_RMB_PER_W = 0.0
PV_SECONDARY_UNIT_COST_RMB_PER_W = 0.0
PV_RELAY_UNIT_COST_RMB_PER_W = 0.0
PV_LOW_VOLTAGE_CONSTRUCTION_UNIT_COST_RMB_PER_W = 0.0
PV_HIGH_VOLTAGE_CONSTRUCTION_UNIT_COST_RMB_PER_W = 0.0
PV_CIVIL_CONSTRUCTION_UNIT_COST_RMB_PER_W = 0.30


class BuildCostResult(BaseModel):
    installed_capacity_wan_kw: float
    roof_capacity_mw: float
    parking_capacity_mw: float
    project_total_price_rmb_per_w: float
    storage_total_cost_wan: float
    pv_total_cost_wan: float
    total_investment_wan: float
    fixed_asset_total_wan: float
    depreciation_base_wan: float
    equipment_cost_wan: float
    roof_equipment_cost_wan: float
    roof_civil_cost_wan: float
    parking_equipment_cost_wan: float
    parking_civil_cost_wan: float
    carport_steel_cost_wan: float
    other_cost_wan: float
    equity_capital_wan: float
    loan_amount_wan: float
    scheduled_loan_amount_wan: float
    insurance_cost_wan_per_year: float


def calculate_build_cost(project_input: NormalizedProjectInput) -> BuildCostResult:
    installed_capacity_wan_kw = round(project_input.pv_capacity_kwp / 10000.0, 8)
    roof_capacity_mw = round(project_input.pv_capacity_kwp / 1000.0, 8)
    parking_capacity_mw = round(project_input.advanced.parking_capacity_mw, 8)

    total_project_cost_wan = round(project_input.storage_total_cost_wan + project_input.pv_total_cost_wan, 6)
    project_total_price_rmb_per_w = round(
        total_project_cost_wan / installed_capacity_wan_kw / 1000.0 if installed_capacity_wan_kw else 0.0,
        6,
    )

    roof_equipment_unit_cost = (
        PV_MODULE_UNIT_COST_RMB_PER_W
        + PV_INVERTER_UNIT_COST_RMB_PER_W
        + PV_SUPPORT_UNIT_COST_RMB_PER_W
        + PV_BRIDGE_UNIT_COST_RMB_PER_W
        + PV_COMBINER_UNIT_COST_RMB_PER_W
        + PV_TRANSFORMER_UNIT_COST_RMB_PER_W
        + PV_SVG_UNIT_COST_RMB_PER_W
        + PV_CABLE_UNIT_COST_RMB_PER_W
        + PV_PRIMARY_UNIT_COST_RMB_PER_W
        + PV_SECONDARY_UNIT_COST_RMB_PER_W
        + PV_RELAY_UNIT_COST_RMB_PER_W
    )
    parking_equipment_unit_cost = (
        PV_MODULE_UNIT_COST_RMB_PER_W
        + PV_INVERTER_UNIT_COST_RMB_PER_W
        + PV_COMBINER_UNIT_COST_RMB_PER_W
        + PV_TRANSFORMER_UNIT_COST_RMB_PER_W
        + PV_SVG_UNIT_COST_RMB_PER_W
        + PV_CABLE_UNIT_COST_RMB_PER_W
        + PV_PRIMARY_UNIT_COST_RMB_PER_W
        + PV_SECONDARY_UNIT_COST_RMB_PER_W
        + PV_RELAY_UNIT_COST_RMB_PER_W
    )
    parking_civil_unit_cost = (
        PV_CIVIL_CONSTRUCTION_UNIT_COST_RMB_PER_W
        + PV_LOW_VOLTAGE_CONSTRUCTION_UNIT_COST_RMB_PER_W
        + PV_HIGH_VOLTAGE_CONSTRUCTION_UNIT_COST_RMB_PER_W
        + max(
            project_total_price_rmb_per_w
            - (
                PV_MODULE_UNIT_COST_RMB_PER_W
                + PV_INVERTER_UNIT_COST_RMB_PER_W
                + PV_SUPPORT_UNIT_COST_RMB_PER_W
                + PV_CARPORT_STEEL_UNIT_COST_RMB_PER_W
                + PV_BRIDGE_UNIT_COST_RMB_PER_W
                + PV_COMBINER_UNIT_COST_RMB_PER_W
                + PV_TRANSFORMER_UNIT_COST_RMB_PER_W
                + PV_SVG_UNIT_COST_RMB_PER_W
                + PV_CABLE_UNIT_COST_RMB_PER_W
                + PV_PRIMARY_UNIT_COST_RMB_PER_W
                + PV_SECONDARY_UNIT_COST_RMB_PER_W
                + PV_RELAY_UNIT_COST_RMB_PER_W
                + PV_LOW_VOLTAGE_CONSTRUCTION_UNIT_COST_RMB_PER_W
                + PV_HIGH_VOLTAGE_CONSTRUCTION_UNIT_COST_RMB_PER_W
                + PV_CIVIL_CONSTRUCTION_UNIT_COST_RMB_PER_W
            ),
            0.0,
        )
    )

    roof_equipment_cost_wan = round(roof_equipment_unit_cost * 100 * roof_capacity_mw + project_input.storage_total_cost_wan, 6)
    parking_equipment_cost_wan = round(parking_equipment_unit_cost * 100 * parking_capacity_mw, 6)
    parking_civil_cost_wan = round(parking_civil_unit_cost * 100 * parking_capacity_mw, 6)
    carport_steel_cost_wan = round(PV_CARPORT_STEEL_UNIT_COST_RMB_PER_W * 100 * parking_capacity_mw, 6)
    other_cost_wan = 0.0
    roof_civil_cost_wan = round(
        max(
            total_project_cost_wan
            - roof_equipment_cost_wan
            - parking_equipment_cost_wan
            - parking_civil_cost_wan
            - carport_steel_cost_wan
            - other_cost_wan,
            0.0,
        ),
        6,
    )
    equipment_cost_wan = round(roof_equipment_cost_wan + parking_equipment_cost_wan, 6)

    fixed_asset_total_wan = round(total_project_cost_wan * project_input.advanced.fixed_asset_ratio, 6)
    input_vat_total_wan = round(
        (
            equipment_cost_wan / (1 + project_input.advanced.equipment_vat_rate) * project_input.advanced.equipment_vat_rate
            + (roof_civil_cost_wan + parking_civil_cost_wan + carport_steel_cost_wan)
            / (1 + project_input.advanced.construction_vat_rate)
            * project_input.advanced.construction_vat_rate
            + other_cost_wan / (1 + project_input.advanced.consulting_vat_rate) * project_input.advanced.consulting_vat_rate
        )
        * project_input.advanced.input_vat_credit_factor,
        6,
    )
    depreciation_base_wan = round(fixed_asset_total_wan - input_vat_total_wan, 6)
    loan_amount_wan = round(equipment_cost_wan * (1 - project_input.advanced.financing_equity_ratio), 6)
    scheduled_loan_amount_wan = round(equipment_cost_wan * project_input.advanced.financing_loan_ratio, 6)
    equity_capital_wan = round(total_project_cost_wan - loan_amount_wan, 6)
    insurance_cost_wan_per_year = round(total_project_cost_wan * project_input.advanced.insurance_rate, 6)

    return BuildCostResult(
        installed_capacity_wan_kw=installed_capacity_wan_kw,
        roof_capacity_mw=roof_capacity_mw,
        parking_capacity_mw=parking_capacity_mw,
        project_total_price_rmb_per_w=project_total_price_rmb_per_w,
        storage_total_cost_wan=project_input.storage_total_cost_wan,
        pv_total_cost_wan=project_input.pv_total_cost_wan,
        total_investment_wan=total_project_cost_wan,
        fixed_asset_total_wan=fixed_asset_total_wan,
        depreciation_base_wan=depreciation_base_wan,
        equipment_cost_wan=equipment_cost_wan,
        roof_equipment_cost_wan=roof_equipment_cost_wan,
        roof_civil_cost_wan=roof_civil_cost_wan,
        parking_equipment_cost_wan=parking_equipment_cost_wan,
        parking_civil_cost_wan=parking_civil_cost_wan,
        carport_steel_cost_wan=carport_steel_cost_wan,
        other_cost_wan=other_cost_wan,
        equity_capital_wan=equity_capital_wan,
        loan_amount_wan=loan_amount_wan,
        scheduled_loan_amount_wan=scheduled_loan_amount_wan,
        insurance_cost_wan_per_year=insurance_cost_wan_per_year,
    )
