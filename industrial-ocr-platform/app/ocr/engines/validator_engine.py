from pydantic import BaseModel, Field, ValidationError
from typing import List, Optional, Tuple, Dict, Any
from app.ocr.engines.base import BaseValidationEngine
from app.core.logger import logger

class ProductDetails(BaseModel):
    heat_no: Optional[str] = Field(default="")
    customer: Optional[str] = Field(default="")
    grade: Optional[str] = Field(default="")
    qty: Optional[float] = Field(default=0.0)
    casting_weight: Optional[float] = Field(default=0.0)
    liquid_weight: Optional[float] = Field(default=0.0)

class QAParameters(BaseModel):
    pouring_temp: Optional[str] = Field(default="")
    hardness_range: Optional[str] = Field(default="")
    chemistry_fe: Optional[str] = Field(default="")
    chemistry_c: Optional[str] = Field(default="")
    chemistry_si: Optional[str] = Field(default="")

class InspectionParameters(BaseModel):
    ultrasonic_test: Optional[str] = Field(default="")
    magnetic_particle: Optional[str] = Field(default="")
    visual_inspection: Optional[str] = Field(default="")

class PouringDetails(BaseModel):
    tapping_temperature: Optional[str] = Field(default="")
    ladle_temperature: Optional[str] = Field(default="")
    excess_metal_ingot_kg: Optional[str] = Field(default="")

class MaterialConsumption(BaseModel):
    scrap_metal_kg: Optional[str] = Field(default="")
    pig_iron_kg: Optional[str] = Field(default="")
    ferro_alloys_kg: Optional[str] = Field(default="")

class LadlePartRow(BaseModel):
    index: Optional[int] = Field(default=0)
    date: Optional[str] = Field(default="")
    heat_no: Optional[str] = Field(default="")
    item: Optional[str] = Field(default="")
    grade: Optional[str] = Field(default="")
    planned_pouring_weight: Optional[float] = Field(default=0.0)
    actual_liquid_poured_kg: Optional[float] = Field(default=0.0)
    pouring_time_sec: Optional[float] = Field(default=0.0)
    pouring_temperature: Optional[str] = Field(default="")
    pouring_observation: Optional[str] = Field(default="")
    weight_diff: Optional[str] = Field(default="")
    ladle_number: Optional[str] = Field(default="")
    tapping_sequence: Optional[int] = Field(default=0)
    pouring_sequence: Optional[int] = Field(default=0)

class CompleteExtractionModel(BaseModel):
    product_details: ProductDetails = Field(default_factory=ProductDetails)
    qa_parameters: QAParameters = Field(default_factory=QAParameters)
    inspection_parameters: InspectionParameters = Field(default_factory=InspectionParameters)
    pouring_details: PouringDetails = Field(default_factory=PouringDetails)
    material_consumption: MaterialConsumption = Field(default_factory=MaterialConsumption)
    table_data: List[LadlePartRow] = Field(default_factory=list)


class PydanticValidationEngine(BaseValidationEngine):
    """Validation engine implementing BaseValidationEngine using Pydantic."""
    
    def validate(self, raw_data: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Validates the raw dictionary structure, cleans fields, and computes validation metrics.
        """
        logger.info("Starting Pydantic validation...")
        errors = []
        validated_data = {}
        
        # Prepare normalized raw data to prevent key errors
        normalized_raw = self._normalize_keys(raw_data)

        try:
            # Attempt parsing into the complete model
            model = CompleteExtractionModel(**normalized_raw)
            validated_data = model.model_dump()
        except ValidationError as val_err:
            logger.warning(f"Pydantic validation failed with {len(val_err.errors())} errors. Initiating fallback cleaning.")
            for err in val_err.errors():
                field_path = " -> ".join([str(loc) for loc in err["loc"]])
                errors.append(f"Field '{field_path}': {err['msg']}")
            
            # Construct a clean model by falling back to safe type defaults
            validated_data = self._clean_and_fallback(normalized_raw)

        # Compute validation score based on valid non-empty fields
        total_fields = 0
        valid_fields = 0
        
        def calculate_completeness(d):
            nonlocal total_fields, valid_fields
            if isinstance(d, dict):
                for k, v in d.items():
                    if isinstance(v, (dict, list)):
                        calculate_completeness(v)
                    else:
                        total_fields += 1
                        if v is not None and v != "" and v != 0.0:
                            valid_fields += 1
            elif isinstance(d, list):
                for item in d:
                    calculate_completeness(item)

        calculate_completeness(validated_data)
        
        validation_score = int((valid_fields / max(total_fields, 1)) * 100)
        logger.info(f"Validation complete. Score: {validation_score}%. Errors: {len(errors)}")
        
        report = {
            "is_valid": len(errors) == 0,
            "validation_score": validation_score,
            "errors": errors
        }
        
        return validated_data, report

    def _normalize_keys(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Ensures section keys match target casing and naming conventions.
        """
        norm = {}
        # Mapping variations of section names to exact schemas
        mapping = {
            "product_details": ["product_details", "productDetails", "product"],
            "qa_parameters": ["qa_parameters", "qaParameters", "qa"],
            "inspection_parameters": ["inspection_parameters", "inspectionParameters", "inspection"],
            "pouring_details": ["pouring_details", "pouringDetails", "pouring"],
            "material_consumption": ["material_consumption", "materialConsumption", "materials_consumed"],
            "table_data": ["table_data", "tableData", "table_rows", "rows", "heat_records"]
        }
        
        for canonical, options in mapping.items():
            found = False
            for opt in options:
                if opt in raw_data:
                    norm[canonical] = raw_data[opt]
                    found = True
                    break
            if not found:
                norm[canonical] = [] if canonical == "table_data" else {}
                
        return norm

    def _clean_and_fallback(self, normalized_raw: Dict[str, Any]) -> Dict[str, Any]:
        """
        Constructs a safe data dictionary, enforcing defaults and cleaning numbers.
        """
        def clean_section(section_name, schema_cls):
            section = normalized_raw.get(section_name, {})
            if not isinstance(section, dict):
                section = {}
            clean_data = {}
            for field_name, field_def in schema_cls.model_fields.items():
                val = section.get(field_name)
                # Clean null, N/A variations to empty string
                if val in (None, "N/A", "n/a", "Na", "NaN", "null"):
                    val = ""
                
                try:
                    # Clean float conversion
                    if field_def.annotation in (float, Optional[float]):
                        if val == "":
                            clean_data[field_name] = 0.0
                        else:
                            # Strip non-numeric chars except dot
                            numeric_str = "".join(c for c in str(val) if c.isdigit() or c == '.')
                            clean_data[field_name] = float(numeric_str) if numeric_str else 0.0
                    # Clean int conversion
                    elif field_def.annotation in (int, Optional[int]):
                        if val == "":
                            clean_data[field_name] = 0
                        else:
                            numeric_str = "".join(c for c in str(val) if c.isdigit())
                            clean_data[field_name] = int(numeric_str) if numeric_str else 0
                    else:
                        clean_data[field_name] = str(val).strip()
                except Exception:
                    clean_data[field_name] = field_def.default if field_def.default is not None else ""
            return clean_data

        # Clean table rows
        table_rows = []
        for r in normalized_raw.get("table_data", []):
            if isinstance(r, dict):
                clean_row = {}
                for field_name, field_def in LadlePartRow.model_fields.items():
                    val = r.get(field_name)
                    if val in (None, "N/A", "n/a", "Na", "NaN", "null"):
                        val = ""
                    try:
                        if field_def.annotation in (float, Optional[float]):
                            if val == "":
                                clean_row[field_name] = 0.0
                            else:
                                numeric_str = "".join(c for c in str(val) if c.isdigit() or c == '.')
                                clean_row[field_name] = float(numeric_str) if numeric_str else 0.0
                        elif field_def.annotation in (int, Optional[int]):
                            if val == "":
                                clean_row[field_name] = 0
                            else:
                                numeric_str = "".join(c for c in str(val) if c.isdigit())
                                clean_row[field_name] = int(numeric_str) if numeric_str else 0
                        else:
                            clean_row[field_name] = str(val).strip()
                    except Exception:
                        clean_row[field_name] = field_def.default if field_def.default is not None else ""
                table_rows.append(clean_row)

        return {
            "product_details": clean_section("product_details", ProductDetails),
            "qa_parameters": clean_section("qa_parameters", QAParameters),
            "inspection_parameters": clean_section("inspection_parameters", InspectionParameters),
            "pouring_details": clean_section("pouring_details", PouringDetails),
            "material_consumption": clean_section("material_consumption", MaterialConsumption),
            "table_data": table_rows
        }
