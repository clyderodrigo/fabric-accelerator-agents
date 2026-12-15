-- One file per table: build-output/m3replica/ddl/<TABLE>.sql. Columns and keys from references/m3-reference/tables/<table>.md.
CREATE TABLE m3_schema_name.MITMAS (
    MMCONO  INT          NOT NULL,
    MMITNO  VARCHAR(20)  NOT NULL,
    MMITDS  VARCHAR(100) NULL,
    MMITGR  VARCHAR(20)  NULL,
    MMSTAT  VARCHAR(2)   NULL,
    MMRGDT  INT          NULL,
    MMLMDT  INT          NULL,
    MMCHNO  INT          NULL,
    CONSTRAINT PK_MITMAS PRIMARY KEY (MMCONO, MMITNO)
);
