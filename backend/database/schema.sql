CREATE TABLE IF NOT EXISTS market_data (
    date DATE NOT NULL, 
    symbol VARCHAR(20) NOT NULL,
    open DOUBLE PRECISION NOT NULL,
	high DOUBLE PRECISION NOT NULL,
	low DOUBLE PRECISION NOT NULL,
	close DOUBLE PRECISION NOT NULL,
	volume BIGINT NOT NULL,
	PRIMARY KEY (symbol, date),
	CHECK (open > 0 AND high > 0 AND low > 0 AND close > 0),
	CHECK (volume >= 0),
	CHECK (high >= open AND high >= close AND high >= low AND low <= open AND low <= close)
);
